#!/usr/bin/env python3
"""Boot clean OpenWrt disk twice on a private QEMU serial console.

The guest has only two restricted user-mode NICs, without port forwards.
No host firewall, network namespace, bridge, TAP, or router is modified.
"""
import argparse
import os
from pathlib import Path
import re
import selectors
import subprocess
import time

class VM:
    def __init__(self, root, lab, log):
        self.log_path=log
        self.log=log.open("wb")
        self.buffer=b""
        self.proc=subprocess.Popen(
            ["qemu-system-x86_64","-machine","pc,accel=tcg","-cpu","max","-smp","2",
             "-m","512","-display","none","-monitor","none","-serial","stdio",
             "-no-reboot","-drive",f"file={root},format=raw,if=virtio",
             "-drive",f"file={lab},format=raw,if=virtio,readonly=on",
             "-netdev","user,id=lan,restrict=on,net=10.0.2.0/24",
             "-device","virtio-net-pci,netdev=lan",
             "-netdev","user,id=wan,restrict=on,net=10.0.3.0/24",
             "-device","virtio-net-pci,netdev=wan"],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0)
        self.selector=selectors.DefaultSelector()
        self.selector.register(self.proc.stdout,selectors.EVENT_READ)

    def wait_for(self,pattern,timeout):
        pattern=re.compile(pattern,re.M)
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            m=pattern.search(self.buffer)
            if m:
                captured=self.buffer[:m.end()]
                self.buffer=self.buffer[m.end():]
                return m,captured
            if not self.selector.select(timeout=min(0.5,max(0,deadline-time.monotonic()))):
                if self.proc.poll() is not None:
                    raise RuntimeError(f"QEMU exited prematurely: {self.proc.returncode}")
                continue
            data=os.read(self.proc.stdout.fileno(),8192)
            if not data:
                raise RuntimeError("QEMU serial ended before expected marker")
            self.log.write(data); self.log.flush()
            self.buffer+=data
            if len(self.buffer)>1024*1024: self.buffer=self.buffer[-1024*1024:]
        raise TimeoutError(f"Serial marker timed out: {pattern.pattern!r}; inspect {self.log_path}")

    def send(self,line):
        self.proc.stdin.write((line+"\n").encode()); self.proc.stdin.flush()

    def ready(self):
        m,_=self.wait_for(rb'Please press Enter to activate this console|root@[^\r\n]+[#] |[\r\n][^\r\n ]+ login: ?',180)
        if b"login:" in m.group():
            self.send("root")
        elif b"press Enter" in m.group():
            self.send("")
        if b"root@" not in m.group():
            self.wait_for(rb'root@[^\r\n]+[#] ',60)
        # OpenWrt askfirst login can discard input sent before the actual shell prompt.
        self.send("echo UPROXY_B1_SHELL_READY")
        self.wait_for(rb'^UPROXY_B1_SHELL_READY\r*$',30)

    def phase(self,release,phase):
        self.ready()
        # Only a fresh lab disk mounted read-only; guest script checks firmware and QEMU DMI.
        self.send(f"mkdir -p /mnt/uproxy-b1-lab && mount -t ext4 -o ro,noload /dev/vdb /mnt/uproxy-b1-lab && sh /mnt/uproxy-b1-lab/guest.sh disposable-qemu-b1 {release} {phase}; echo UPROXY_B1_RC:$?")
        m,captured=self.wait_for(rb'^UPROXY_B1_RC:([0-9]+)\r*$',180)
        print(captured.decode("utf-8",errors="replace")[-20000:],flush=True)
        if m.group(1)!=b"0":
            raise RuntimeError(f"Guest phase {phase} failed with rc={m.group(1).decode()}")
        # Poweroff/reboot through guest procd, then restart the same disk with a new QEMU.
        self.send("sync; reboot")
        deadline=time.monotonic()+60
        while self.proc.poll() is None:
            if time.monotonic()>=deadline:
                raise RuntimeError("Guest did not complete clean reboot")
            if self.selector.select(timeout=0.5):
                data=os.read(self.proc.stdout.fileno(),8192)
                if data:
                    self.log.write(data); self.log.flush()
        # Preserve remaining shutdown messages.
        tail=self.proc.stdout.read()
        if tail: self.log.write(tail); self.log.flush()
        if self.proc.returncode!=0:
            raise RuntimeError(f"Guest reboot exit {self.proc.returncode}")
        print(f"PASS guest {phase} clean reboot",flush=True)

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try: self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired: self.proc.kill(); self.proc.wait()
        self.selector.close(); self.log.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--release",choices=["25.12.6","24.10.8"],required=True)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--lab",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    args.report.mkdir(parents=True,exist_ok=True)
    for phase in ("first","second"):
        print(f"Starting OpenWrt {args.release} phase {phase} in QEMU TCG",flush=True)
        vm=VM(args.root.resolve(),args.lab.resolve(),args.report/f"serial-{phase}.log")
        try:
            vm.phase(args.release,phase)
        except Exception:
            print(vm.log_path.read_bytes()[-12000:].decode("utf-8",errors="replace"),flush=True)
            raise
        finally:
            vm.close()
    print(f"PASS: official OpenWrt {args.release} guest boot, install, upgrade, reboot, uninstall, local network and core smoke",flush=True)

if __name__=="__main__": main()
