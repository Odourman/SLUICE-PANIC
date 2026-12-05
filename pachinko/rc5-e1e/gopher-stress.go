package main
import (
 "fmt"
 "os"
 "crypto/sha256"
 "encoding/json"
 "strconv"
 "math/rand"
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
 if fmt.Sprintf("%x",sha256.Sum256(raw))!=os.Args[2]{panic("wrong ROM")}
 tv,e:=television.NewTelevision("NTSC");check(e);defer tv.End();tv.SetFPSLimit(false)
 dig,e:=digest.NewVideo(tv);check(e)
 vcs,e:=hardware.NewVCS(environment.MainEmulation,tv,nil,nil);check(e);vcs.Env.Normalise()
 loader,e:=cartridgeloader.NewLoaderFromFilename(rom,"F6","AUTO",nil);check(e);defer loader.Close();check(setup.AttachCartridge(vcs,loader,nil))
 emit:=json.NewEncoder(os.Stdout)
 event:=func(p plugging.PortID,ev ports.Event,d ports.EventData){ok,e:=vcs.Input.HandleInputEvent(ports.InputEvent{Port:p,Ev:ev,D:d});check(e);if !ok{panic(fmt.Sprintf("not handled %s %s",p,ev))}}
 fire,sel,reset:=false,false,false;dir:=ports.Centre
 profile:=os.Args[3]; n,e:=strconv.Atoi(os.Args[4]);check(e);rng:=rand.New(rand.NewSource(20261205))
 for f:=0;f<n;f++{
  r:=vcs.Mem.RAM.RAM;nf,ns,nr:=false,false,false;nd:=ports.Centre
  if f==5 && (profile=="expert" || profile=="chaos"){ns=true}
  if f==8 {nf=true}
  if f>8 {
   if profile=="chaos" {
    nf=rng.Intn(5)==0; if f%127==0{ns=true};if f%487==0{nr=true}
    k:=rng.Intn(3);if k==1{nd=ports.Up}else if k==2{nd=ports.Down}
    if r[0]!=1&&r[32]==0&&f%17==0{nf=true}
   }else if profile=="lifecycle"{
    t:=f%1800; if t<15{nr=t==1;nf=t==8};if t==1700{ns=true}
    if r[0]!=1&&r[32]==0&&t>100&&t<1650&&f%17==0{nf=true}
   }else if f%4==0{
    if r[0]!=1 {if r[32]==0{nf=true}} else {
      best,j:=-1,-1
      for k:=0;k<int(r[2])&&k<4;k++{
       kind,pos:=r[11+k],int(r[15+k]);opened:=r[4]&(1<<k)!=0
       if (kind==1&&!opened || kind==2&&opened || kind==7&&!opened)&&pos>best{best,j=pos,k}
      }
      if j>=0{if j==int(r[3]){nf=true}else if j<int(r[3]){nd=ports.Up}else{nd=ports.Down}}
    }
   }
  }
  if nf!=fire{event(plugging.PortLeft,ports.Fire,nf);fire=nf}
  if ns!=sel{event(plugging.PortPanel,ports.PanelSelect,ns);sel=ns}
  if nr!=reset{event(plugging.PortPanel,ports.PanelReset,nr);reset=nr}
  if nd!=dir{if dir!=ports.Centre{event(plugging.PortLeft,dir,ports.DataStickFalse)};if nd!=ports.Centre{event(plugging.PortLeft,nd,ports.DataStickSet)};dir=nd}
  check(vcs.RunForFrameCount(1,func()(govern.State,error){if vcs.CPU.Jammed{return govern.Ending,fmt.Errorf("CPU JAM")};return govern.Running,nil}))
  r=vcs.Mem.RAM.RAM;direction:="centre";if dir==ports.Up{direction="up"}else if dir==ports.Down{direction="down"}
  check(emit.Encode(map[string]any{"frame":f,"raster":tv.GetFrameInfo().TotalScanlines,"mode":r[0],"lives":r[1],"active":r[2],"keeper":r[3],"gates":r[4],"level":r[5],"score":fmt.Sprintf("%02x%02x%02x",r[10],r[9],r[8]),"best":fmt.Sprintf("%02x%02x%02x",r[90],r[89],r[88]),"round":r[6],"dirty":r[7],"variant":r[86],"fire":fire,"select":sel,"reset":reset,"direction":direction,"ram":fmt.Sprintf("%x",r[:91]),"video":dig.Hash()}))
 }
}
