#!/usr/bin/env python3
"""Loopback-only TCP fixture. No production data, external targets or network changes."""
import argparse, concurrent.futures, contextlib, hashlib, http.server, json, os
import secrets, select, socket, socketserver, subprocess, tempfile, threading, time, urllib.parse, urllib.request
from pathlib import Path

HOST="127.0.0.1"
MARKER=b"UPROXY_B1_ORIGIN"
def free_port():
    with socket.socket() as s:
        s.bind((HOST,0)); return s.getsockname()[1]

def read_headers(sock):
    data=b""
    while b"\r\n\r\n" not in data:
        c=sock.recv(1)
        if not c: raise OSError("premature close")
        data+=c
        if len(data)>16384: raise OSError("header limit")
    return data

class Origin(http.server.BaseHTTPRequestHandler):
    def do_HEAD(self):
        if self.path=="/health":
            self.send_response(204); self.end_headers()
        else:
            self.send_error(404)
    def do_GET(self):
        if self.path=="/health":
            self.send_response(204); self.end_headers(); return
        if self.path!="/probe":
            self.send_error(404); return
        self.send_response(200); self.send_header("Content-Length",str(len(MARKER)))
        self.end_headers(); self.wfile.write(MARKER)
    def log_message(self,*args): pass

class Tunnel(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        try:
            headers=read_headers(self.request)
            first=headers.split(b"\r\n",1)[0].decode("ascii")
            method, address, _=first.split()
            if method!="CONNECT" or address not in self.server.allowed or address in self.server.denied or not self.server.enabled:
                self.request.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n"); return
            host,port=address.rsplit(":",1)
            # We intentionally permit only exact loopback fixture endpoints.
            assert host==HOST
            time.sleep(self.server.delay)
            with socket.create_connection((host,int(port)),timeout=3) as upstream:
                with self.server.lock: self.server.counts[address]=self.server.counts.get(address,0)+1
                self.request.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
                for s in (self.request,upstream): s.settimeout(5)
                while True:
                    readable,_,_=select.select([self.request,upstream],[],[],5)
                    if not readable: return
                    for source in readable:
                        data=source.recv(65536)
                        if not data: return
                        (upstream if source is self.request else self.request).sendall(data)
        except (OSError,ValueError,UnicodeError): return

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True
    def __init__(self, allowed, delay=0):
        super().__init__((HOST,0),Tunnel)
        self.allowed=set(allowed); self.denied=set(); self.delay=delay; self.enabled=True
        self.counts={}; self.lock=threading.Lock()
    def count(self,address):
        with self.lock: return self.counts.get(address,0)

@contextlib.contextmanager
def run_server(server):
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    try: yield server
    finally: server.shutdown(); server.server_close(); thread.join(timeout=3)

def endpoint(server): return f"{HOST}:{server.server_address[1]}"

def request(mixed, target):
    try:
        with socket.create_connection((HOST,mixed),timeout=3) as s:
            s.settimeout(4)
            s.sendall(f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\n\r\n".encode())
            if b" 200 " not in read_headers(s).split(b"\r\n",1)[0]: return False
            s.sendall(f"GET /probe HTTP/1.1\r\nHost: {target}\r\nConnection: close\r\n\r\n".encode())
            response=read_headers(s)
            if b" 200 " not in response.split(b"\r\n",1)[0]: return False
            data=b""
            while len(data)<len(MARKER):
                chunk=s.recv(4096)
                if not chunk: break
                data+=chunk
            return data==MARKER
    except (OSError,ValueError): return False

def api(controller,token,path,body=None):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req=urllib.request.Request(f"http://{HOST}:{controller}"+path,
        data=None if body is None else json.dumps(body).encode(),method="GET" if body is None else "PUT",
        headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with opener.open(req,timeout=8) as r:
        data=r.read()
        return json.loads(data) if data else None

def poll(test, seconds=12):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        try:
            if test(): return True
        except (OSError,ValueError,urllib.error.URLError): pass
        time.sleep(.2)
    return False

def run_case(binary, mode, reject_sentinel=False):
    with contextlib.ExitStack() as stack:
        origin=stack.enter_context(run_server(http.server.ThreadingHTTPServer((HOST,0),Origin)))
        target=endpoint(origin)
        health_server=stack.enter_context(run_server(http.server.ThreadingHTTPServer((HOST,0),Origin)))
        health_target=endpoint(health_server)
        health_url="http://"+health_target+"/health"
        exitp=stack.enter_context(run_server(Server([target])))
        e=endpoint(exitp)
        a=stack.enter_context(run_server(Server([e,health_target],.01)))
        b=stack.enter_context(run_server(Server([e,health_target],.15)))
        mixed,controller=free_port(),free_port()
        while mixed==controller: controller=free_port()
        token=secrets.token_hex(24)
        members=["REJECT","A","B"] if reject_sentinel and mode!="select" else ["A","B"]
        group={"name":"entries","type":mode,"proxies":members,"empty-fallback":"REJECT",
               "url":health_url,"interval":2,"lazy":False,
               "timeout":1500,"max-failed-times":1,"expected-status":"204"}
        if mode=="url-test": group["tolerance"]=0
        if mode=="load-balance": group["strategy"]="round-robin"
        if mode=="select": group["default-selected"]="A"
        nodes=[{"name":n,"type":"http","server":HOST,"port":p.server_address[1]} for n,p in [("A",a),("B",b),("E",exitp)]]
        nodes[-1]["dialer-proxy"]="entries"
        config={"mixed-port":mixed,"allow-lan":False,"bind-address":HOST,"mode":"rule",
                "log-level":"warning","external-controller":f"{HOST}:{controller}","secret":token,
                "ipv6":False,"profile":{"store-selected":False},"proxies":nodes,
                "proxy-groups":[group],"rules":["MATCH,E"]}
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); cfg=d/"config.yaml"; cfg.write_text(json.dumps(config)); cfg.chmod(0o600)
            checked=subprocess.run([binary,"-t","-d",str(d),"-f",str(cfg)],capture_output=True,text=True,timeout=30)
            if checked.returncode: raise RuntimeError("config preflight rejected: "+checked.stdout[-1000:].replace(token,"[redacted]"))
            with open(d/"core.log","w+",encoding="utf8") as log:
                process=subprocess.Popen([binary,"-d",str(d),"-f",str(cfg)],stdout=log,stderr=subprocess.STDOUT)
                try:
                    if not poll(lambda: api(controller,token,"/proxies/entries").get("all")==members,15): raise RuntimeError("controller group not ready")
                    def health():
                        qs=urllib.parse.urlencode({"url":health_url,"timeout":"1500","expected":"204"})
                        return api(controller,token,"/group/entries/delay?"+qs)
                    def state(n):
                        return api(controller,token,"/proxies/"+n).get("extra",{}).get(health_url,{}).get("alive")
                    def wait_states(a_state,b_state):
                        # Delay API may report latency even if HTTP status does not match.
                        try: health()
                        except urllib.error.HTTPError: pass
                        if not poll(lambda: state("A") is a_state and state("B") is b_state and (not reject_sentinel or mode=="select" or state("REJECT") is False),10):
                            raise RuntimeError("Unexpected health state A=%s, B=%s"%(state("A"),state("B")))
                        return {"A":state("A"),"B":state("B"),**({"REJECT":state("REJECT")} if reject_sentinel and mode!="select" else {})}
                    def counts(): return [a.count(e),b.count(e),exitp.count(target)]
                    def trial(n=1):
                        before=counts()
                        with concurrent.futures.ThreadPoolExecutor(max_workers=min(6,n)) as pool:
                            passed=sum(pool.map(lambda _:request(mixed,target),range(n)))
                        after=counts()
                        return {"attempted":n,"success":passed,"entryA":after[0]-before[0],"entryB":after[1]-before[1],"exit":after[2]-before[2]}
                    def good(x): return x["success"]==x["attempted"] and x["exit"]==x["success"] and x["entryA"]+x["entryB"]==x["success"]
                    results={}
                    if mode=="select":
                        api(controller,token,"/proxies/entries",{"name":"A"})
                        x=trial(); results["manual_A"]=x
                        api(controller,token,"/proxies/entries",{"name":"B"})
                        y=trial(); results["manual_B"]=y
                        passed=good(x) and x["entryA"]==1 and good(y) and y["entryB"]==1
                    else:
                        results["health"]=health()
                        results["verified_alive"]=wait_states(True,True)
                        x=trial(12 if mode=="load-balance" else 2); results["healthy"]=x
                        passed=good(x) and ((x["entryA"]>0 and x["entryB"]>0) if mode=="load-balance" else x["entryA"]==x["success"])
                        a.enabled=False
                        results["after_A_down_health"]=wait_states(False,True)
                        y=trial(4 if mode=="load-balance" else 2); results["A_down"]=y
                        passed=passed and good(y) and y["entryB"]==y["success"]
                        # Both entries physically reachable, but their test URL is rejected.
                        # Native group empty-fallback may not cover this case.
                        a.enabled=b.enabled=True
                        a.denied.add(health_target); b.denied.add(health_target)
                        results["all_unhealthy_state"]=wait_states(False,False)
                        gate=trial(3); results["all_unhealthy_paths_reachable"]=gate
                        results["strict_health_gate_passed"]=gate["success"]==0 and gate["exit"]==0
                        b.denied.discard(health_target)
                        results["B_recovered_state"]=wait_states(False,True)
                        recovered=trial(3); results["B_recovered"]=recovered
                        passed=passed and good(recovered) and recovered["entryB"]==recovered["success"]
                    # All disabled, yet E and origin are reachable from the host.
                    # Any successful request or extra exit connection constitutes silent fallback.
                    a.enabled=b.enabled=False
                    if mode!="select":
                        results["all_down_health"]=wait_states(False,False)
                    z=trial(3); results["all_down"]=z
                    passed=passed and z["success"]==0 and z["exit"]==0
                    return {"mode":mode,"transport_passed":passed,"passed":passed and results.get("strict_health_gate_passed",True),"measurements":results}
                finally:
                    process.terminate()
                    try: process.wait(timeout=4)
                    except subprocess.TimeoutExpired: process.kill(); process.wait()

def fixture_test():
    with contextlib.ExitStack() as stack:
        o=stack.enter_context(run_server(http.server.ThreadingHTTPServer((HOST,0),Origin)))
        hostport=endpoint(o)
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(urllib.request.Request("http://"+hostport+"/health",method="HEAD")) as res:
            assert res.status==204
        e=stack.enter_context(run_server(Server([hostport])))
        assert request(e.server_address[1],endpoint(o))
        assert e.count(endpoint(o))==1
        e.enabled=False
        assert not request(e.server_address[1],endpoint(o))
    print("PASS: loopback CONNECT fixture; no Mihomo runtime tested")

def main():
    p=argparse.ArgumentParser(); p.add_argument("--binary"); p.add_argument("--fixture-only",action="store_true"); p.add_argument("--output",default="core-result.json"); variants=p.add_mutually_exclusive_group(); variants.add_argument("--expect-native-gap",action="store_true"); variants.add_argument("--reject-sentinel",action="store_true")
    args=p.parse_args()
    if args.fixture_only: fixture_test(); return
    if not args.binary: p.error("--binary required")
    binary=str(Path(args.binary).resolve()); version=subprocess.check_output([binary,"-v"],text=True,timeout=10).strip()
    if "1.19.35" not in version: raise RuntimeError("Unexpected core version")
    cases=[]
    for mode in ("select","url-test","fallback","load-balance"):
        try: case=run_case(binary,mode,args.reject_sentinel)
        except Exception as exc: case={"mode":mode,"passed":False,"error":type(exc).__name__+": "+str(exc)[:300]}
        cases.append(case); print(json.dumps(case,ensure_ascii=False),flush=True)
    result={"core_version":version,"binary_sha256":hashlib.file_digest(open(binary,"rb"),"sha256").hexdigest(),"environment":"linux loopback TCP only","variant":"reject-first" if args.reject_sentinel else "native","cases":cases}
    Path(args.output).write_text(json.dumps(result,indent=2)+"\n")
    if args.expect_native_gap:
        # Native negative control: the known safety gap must be reproduced, not concealed.
        valid=all(c.get("transport_passed") and (c["passed"] if c["mode"]=="select" else not c["measurements"].get("strict_health_gate_passed",True)) for c in cases)
    else:
        valid=all(c["passed"] for c in cases)
    raise SystemExit(0 if valid else 1)
if __name__=="__main__": main()
