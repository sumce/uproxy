// Isolated B1 storage/toolchain proof, not application code.
package main

import (
 "encoding/json"
 "fmt"
 "os"
 "path/filepath"
 "runtime"
 "strings"
 "time"
)

type Snapshot struct {
 Revision int `json:"revision"`
 Nodes []string `json:"nodes"`
}

func writeSnapshot(path string, value Snapshot, crash string) error {
 data, err := json.Marshal(value)
 if err != nil { return err }
 f, err := os.CreateTemp(filepath.Dir(path), ".draft-*")
 if err != nil { return err }
 defer os.Remove(f.Name())
 if err=f.Chmod(0600); err!=nil { f.Close(); return err }
 if _,err=f.Write(data); err!=nil { f.Close(); return err }
 if err=f.Sync(); err!=nil { f.Close(); return err }
 if err=f.Close(); err!=nil { return err }
 if crash=="before-rename" { os.Exit(73) }
 if err=os.Rename(f.Name(),path); err!=nil { return err }
 if crash=="after-rename" { os.Exit(74) }
 dir,err:=os.Open(filepath.Dir(path))
 if err!=nil {return err}
 defer dir.Close()
 return dir.Sync()
}
func snapshot(i int) Snapshot {
 return Snapshot{i, make([]string, 512)}
}
func sample(i int) Snapshot {
 s:=snapshot(i)
 for j:=range s.Nodes { s.Nodes[j]=fmt.Sprintf("node-%04d-%s",j,strings.Repeat("x",128)) }
 return s
}
func main(){
 // Only temporary directories explicitly supplied by the test or newly created here.
 if len(os.Args)==4 && os.Args[1]=="crash" {
  if e:=writeSnapshot(os.Args[2],sample(2),os.Args[3]);e!=nil {panic(e)}
  return
 }
 dir,err:=os.MkdirTemp("","uproxy-b1-*")
 if err!=nil {panic(err)}
 defer os.RemoveAll(dir)
 path:=filepath.Join(dir,"snapshot.json")
 started:=time.Now()
 for i:=1;i<=40;i++ {
  if err:=writeSnapshot(path,sample(i),"");err!=nil {panic(err)}
 }
 state,err:=os.ReadFile(path)
 if err!=nil {panic(err)}
 var got Snapshot
 if err=json.Unmarshal(state,&got);err!=nil||got.Revision!=40 {panic("snapshot recovery failed")}
 var mem runtime.MemStats
 runtime.ReadMemStats(&mem)
 fmt.Printf("{\"go\":%q,\"arch\":%q,\"writes\":40,\"nodes\":512,\"elapsed_ms\":%d,\"snapshot_bytes\":%d,\"heap_alloc_bytes\":%d}\n",runtime.Version(),runtime.GOARCH,time.Since(started).Milliseconds(),len(state),mem.HeapAlloc)
}
