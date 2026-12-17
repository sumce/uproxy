package main

import (
 "encoding/json"
 "os"
 "os/exec"
 "path/filepath"
 "testing"
)

func TestCrashChild(t *testing.T) {
 if os.Getenv("UPROXY_B1_CHILD")!="1" { return }
 if err:=writeSnapshot(os.Getenv("UPROXY_B1_PATH"),sample(2),os.Getenv("UPROXY_B1_CRASH"));err!=nil {panic(err)}
 os.Exit(1)
}
func TestAtomicReplacement(t *testing.T) {
 for _,tc:=range []struct{stage string; code,revision int}{{"before-rename",73,1},{"after-rename",74,2}}{
  t.Run(tc.stage,func(t *testing.T){
   path:=filepath.Join(t.TempDir(),"draft.json")
   if err:=writeSnapshot(path,sample(1),"");err!=nil {t.Fatal(err)}
   cmd:=exec.Command(os.Args[0],"-test.run=^TestCrashChild$")
   cmd.Env=append(os.Environ(),"UPROXY_B1_CHILD=1","UPROXY_B1_PATH="+path,"UPROXY_B1_CRASH="+tc.stage)
   err:=cmd.Run()
   if exit,ok:=err.(*exec.ExitError);!ok||exit.ExitCode()!=tc.code {t.Fatalf("wrong crash code: %v",err)}
   data,err:=os.ReadFile(path);if err!=nil {t.Fatal(err)}
   var state Snapshot
   if err=json.Unmarshal(data,&state);err!=nil||state.Revision!=tc.revision||len(state.Nodes)!=512 {t.Fatalf("invalid recovered snapshot: rev %d; %v",state.Revision,err)}
  })
 }
}
