#!/usr/bin/env python3
import json, os, sqlite3, statistics, tempfile, time
from pathlib import Path
def stats(t):return {"writes":len(t),"median_ms":round(statistics.median(t)*1000,3),"max_ms":round(max(t)*1000,3)}
def snapshot(rev):return {"revision":rev,"nodes":[f"node-{i:04d}-"+("x"*128) for i in range(512)]}
def run():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d); t=[]
        for i in range(1,41):
            start=time.perf_counter()
            with (path/"tmp").open("w") as f:
                os.fchmod(f.fileno(),0o600)
                json.dump(snapshot(i),f); f.flush(); os.fsync(f.fileno())
            os.replace(path/"tmp",path/"draft")
            fd=os.open(path,os.O_DIRECTORY)
            try: os.fsync(fd)
            finally:os.close(fd)
            t.append(time.perf_counter()-start)
        assert json.loads((path/"draft").read_text())["revision"]==40
        atomic=stats(t)|{"bytes":(path/"draft").stat().st_size}
        db=path/"snap.db"; conn=sqlite3.connect(db); conn.execute("PRAGMA journal_mode=WAL"); conn.execute("PRAGMA synchronous=FULL")
        conn.execute("CREATE TABLE snapshots (id INTEGER PRIMARY KEY CHECK(id=1),data TEXT)"); conn.commit(); t=[]
        for i in range(1,41):
            start=time.perf_counter()
            with conn: conn.execute("INSERT INTO snapshots VALUES (1,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data",(json.dumps(snapshot(i)),))
            t.append(time.perf_counter()-start)
        assert json.loads(conn.execute("SELECT data FROM snapshots WHERE id=1").fetchone()[0])["revision"]==40
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)"); conn.close()
        return {"scope":"Python host FS only, no OpenWrt flash or Go SQLite driver","sqlite_version":sqlite3.sqlite_version,"nodes_per_snapshot":512,"atomic_json":atomic,"sqlite_wal":stats(t)|{"bytes":db.stat().st_size}}
if __name__=="__main__":print(json.dumps(run(),indent=2))
