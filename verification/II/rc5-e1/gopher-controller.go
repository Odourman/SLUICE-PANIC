package main
import (
 "fmt"
 "os"
 "crypto/sha256"
 "encoding/json"
 "github.com/jetsetilly/gopher2600/cartridgeloader"
 "github.com/jetsetilly/gopher2600/debugger/govern"
 "github.com/jetsetilly/gopher2600/digest"
 "github.com/jetsetilly/gopher2600/environment"
 "github.com/jetsetilly/gopher2600/hardware"
 "github.com/jetsetilly/gopher2600/hardware/riot/ports"
 "github.com/jetsetilly/gopher2600/hardware/riot/ports/plugging"
 "github.com/jetsetilly/gopher2600/hardware/television"
 "github.com/jetsetilly/gopher2600/setup"
)
func check(e error){if e!=nil{panic(e)}}
func main(){
 rom:=os.Args[1]; raw,e:=os.ReadFile(rom);check(e)
 if fmt.Sprintf("%x",sha256.Sum256(raw))!="698711fbbb8f2a0c71fe86464890d3be35cba312e1df4cdff7653a6adb71bec4"{panic("wrong ROM")}
 tv,e:=television.NewTelevision("NTSC");check(e);defer tv.End();tv.SetFPSLimit(false)
 dig,e:=digest.NewVideo(tv);check(e)
 vcs,e:=hardware.NewVCS(environment.MainEmulation,tv,nil,nil);check(e);vcs.Env.Normalise()
 loader,e:=cartridgeloader.NewLoaderFromFilename(rom,"F6","AUTO",nil);check(e);defer loader.Close();check(setup.AttachCartridge(vcs,loader,nil))
 emit:=json.NewEncoder(os.Stdout)
 event:=func(p plugging.PortID,ev ports.Event,d ports.EventData){ok,e:=vcs.Input.HandleInputEvent(ports.InputEvent{Port:p,Ev:ev,D:d});check(e);if !ok{panic(fmt.Sprintf("not handled %s %s",p,ev))}}
 fire,sel,reset:=false,false,false;dir:=ports.Centre
 for f:=0;f<6000;f++{
  r:=vcs.Mem.RAM.RAM;nf,ns,nr:=false,false,false;nd:=ports.Centre
  // Identical external schedule in separate standard/instrumented Stella runs; first two deliberate losses then adaptive play.
  if f==8||f==1200||f==2500 {nf=true}
  if f==1100||f==1101||f==1102 {ns=true}
  if f==2450 {nr=true}
  if f>2510 && f%5==0{
   if r[0]!=1 {nf=true} else {
    best,j:=-1,-1
    for k:=0;k<int(r[2])&&k<4;k++{
     kind,pos:=r[11+k],int(r[15+k]);opened:=r[4]&(1<<k)!=0
     if (kind==1&&!opened || kind==2&&opened || kind==7&&!opened)&&pos>best{best,j=pos,k}
    }
    if j>=0{if j==int(r[3]){nf=true}else if j<int(r[3]){nd=ports.Up}else{nd=ports.Down}}
   }
  }
  if f>30&&f<150{nf=f%23==0;if f%40<9{nd=ports.Down}}
  if nf!=fire{event(plugging.PortLeft,ports.Fire,nf);fire=nf}
  if ns!=sel{event(plugging.PortPanel,ports.PanelSelect,ns);sel=ns}
  if nr!=reset{event(plugging.PortPanel,ports.PanelReset,nr);reset=nr}
  if nd!=dir{if dir!=ports.Centre{event(plugging.PortLeft,dir,ports.DataStickFalse)};if nd!=ports.Centre{event(plugging.PortLeft,nd,ports.DataStickSet)};dir=nd}
  check(vcs.RunForFrameCount(1,func()(govern.State,error){if vcs.CPU.Jammed{return govern.Ending,fmt.Errorf("CPU JAM")};return govern.Running,nil}))
  r=vcs.Mem.RAM.RAM;direction:="centre";if dir==ports.Up{direction="up"}else if dir==ports.Down{direction="down"}
  check(emit.Encode(map[string]any{"frame":f,"raster":tv.GetFrameInfo().TotalScanlines,"mode":r[0],"lives":r[1],"active":r[2],"keeper":r[3],"gates":r[4],"level":r[5],"score":fmt.Sprintf("%02x%02x%02x",r[10],r[9],r[8]),"best":fmt.Sprintf("%02x%02x%02x",r[90],r[89],r[88]),"round":r[6],"dirty":r[7],"variant":r[86],"fire":fire,"select":sel,"reset":reset,"direction":direction,"ram":fmt.Sprintf("%x",r[:91]),"video":dig.Hash()}))
 }
}
