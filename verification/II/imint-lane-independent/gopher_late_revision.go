package main
import (
 "fmt"
 "os"
 "crypto/sha256"
 "encoding/json"
 "encoding/binary"
 "bufio"
 "strconv"
 "github.com/jetsetilly/gopher2600/hardware/memory"
 "github.com/jetsetilly/gopher2600/hardware/television/signal"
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
 rev:=vcs.Env.Prefs.Revision
 rev.LatePFx.Set(true)
 rev.LateColor.Set(true)
 rev.LateVDELGRP0.Set(true)
 rev.LateVDELGRP1.Set(true)
 if !rev.Live.LatePFx.Load().(bool)||!rev.Live.LateColor.Load().(bool)||!rev.Live.LateVDELGRP0.Load().(bool)||!rev.Live.LateVDELGRP1.Load().(bool){panic("revision prefs")}
 fmt.Fprintln(os.Stderr,"REVISION_PROFILE LatePFx=true LateColor=true LateVDELGRP0=true LateVDELGRP1=true")
 
 loader,e:=cartridgeloader.NewLoaderFromFilename(rom,"F6","AUTO",nil);check(e);defer loader.Close();check(setup.AttachCartridge(vcs,loader,nil))
 emit:=json.NewEncoder(os.Stdout)
 af,e:=os.Create(os.Args[3]);check(e);defer af.Close()
 bh,ih,ah:=sha256.New(),sha256.New(),sha256.New()
 sh,arh:=sha256.New(),sha256.New()
 timedAudio,timedTIA,timedHot:=sha256.New(),sha256.New(),sha256.New()
 tf,e:=os.Create(os.Args[3]+".tia");check(e);defer tf.Close();tw:=bufio.NewWriter(tf);defer tw.Flush()
 frame:=0
 var fixtures []map[string][]int
 fixtureBytes,err:=os.ReadFile(os.Args[4]);check(err);check(json.Unmarshal(fixtureBytes,&fixtures));if len(fixtures)!=120{panic("fixture count")}
 var baselineRAM []byte
 var reserved int
 var busN,insN,audioN,removed,dummy,hotspots,timerReads,audioWrites int
 minsp:=255
 memory.VerificationBusHook=func(addr uint16,data uint8,write bool) {
  p:=addr&0x1fff;bank:=vcs.Mem.Cart.GetBank(0x1000).Number
  var rec [14]byte
  binary.LittleEndian.PutUint16(rec[:2],addr)
  rec[2]=data;if write{rec[3]=1};rec[4]=byte(bank)
  binary.LittleEndian.PutUint16(rec[5:7],vcs.CPU.PC.Address())
  rec[7]=byte(vcs.CPU.SP.Address());rec[8]=vcs.CPU.A.Value();rec[9]=vcs.CPU.X.Value();rec[10]=vcs.CPU.Y.Value();rec[11]=vcs.CPU.Status.Value()
  if vcs.CPU.PhantomMemAccess{rec[12]=1;dummy++}
  bh.Write(rec[:]);busN++
  var seq [8]byte;binary.LittleEndian.PutUint64(seq[:],uint64(busN));sh.Write(seq[:]);sh.Write(rec[:2]);sh.Write(rec[3:8]);sh.Write(rec[12:13]);
  if write && p&0x1280==0 && p&63>=0x15 && p&63<=0x1a {arh.Write(seq[:]);arh.Write(rec[:8])}
  if (write && p&0x1280==0) || (p>=0x1ff6&&p<=0x1ff9) {
   co:=tv.GetCoords();var t [22]byte;binary.LittleEndian.PutUint32(t[:4],uint32(frame));binary.LittleEndian.PutUint32(t[4:8],uint32(co.Frame));binary.LittleEndian.PutUint32(t[8:12],uint32(co.Scanline));binary.LittleEndian.PutUint32(t[12:16],uint32(int32(co.Clock)));binary.LittleEndian.PutUint16(t[16:18],vcs.CPU.PC.Address());binary.LittleEndian.PutUint16(t[18:20],p);t[20]=data;t[21]=byte(bank)
   if write&&p&0x1280==0 {timedTIA.Write(t[:]);if p&63>=0x15&&p&63<=0x1a {timedAudio.Write(t[:])};if frame<12||frame>=108&&frame<124||frame>=240 {_,e:=tw.Write(t[:]);check(e)}}
   if p>=0x1ff6&&p<=0x1ff9 {timedHot.Write(t[:])}
  }
  if write && p&0x1280==0x80 && p&127>=91 && p&127<=103 {reserved++}
  if int(rec[7])<minsp{minsp=int(rec[7])}
  if p>=0x1ff6&&p<=0x1ff9{hotspots++}
  if !write&&p==0x284{timerReads++}
  if write&&p&0x1280==0&&p&63>=0x15&&p&63<=0x1a{audioWrites++}
  if bank==1&&(p>=0x152a&&p<0x1545||p>=0x155e&&p<0x1565||p>=0x1950&&p<0x1982)||bank==2&&p>=0x12bf&&p<0x12e7||bank==3&&p>=0x1000&&p<0x1185{removed++}
 }
 television.VerificationAudioHook=func(s signal.AudioSignalAttributes){b:=[]byte{s.AudioChannel0,s.AudioChannel1};ah.Write(b);_,e:=af.Write(b);check(e);audioN++}

 event:=func(p plugging.PortID,ev ports.Event,d ports.EventData){ok,e:=vcs.Input.HandleInputEvent(ports.InputEvent{Port:p,Ev:ev,D:d});check(e);if !ok{panic(fmt.Sprintf("not handled %s %s",p,ev))}}
 fire,sel,reset:=false,false,false;dir:=ports.Centre
 for f:=0;f<240+3*len(fixtures);f++{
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
  if f>=240 {
   if f==240 {baselineRAM=append([]byte(nil),r[:91]...)}
   copy(r[:91],baselineRAM)
   for key,vals:=range fixtures[(f-240)/3] {off,err:=strconv.Atoi(key);check(err);if off<0||off+len(vals)>91 {panic("fixture bounds")};for j,v:=range vals {if v<0||v>255 {panic("fixture value")};r[off+j]=byte(v)}}
   nf,ns,nr=false,false,false;nd=ports.Centre
  }
  if nf!=fire{event(plugging.PortLeft,ports.Fire,nf);fire=nf}
  if ns!=sel{event(plugging.PortPanel,ports.PanelSelect,ns);sel=ns}
  if nr!=reset{event(plugging.PortPanel,ports.PanelReset,nr);reset=nr}
  if nd!=dir{if dir!=ports.Centre{event(plugging.PortLeft,dir,ports.DataStickFalse)};if nd!=ports.Centre{event(plugging.PortLeft,nd,ports.DataStickSet)};dir=nd}
  frame=f;timedAudio.Reset();timedTIA.Reset();timedHot.Reset();bh.Reset();ih.Reset();ah.Reset();sh.Reset();arh.Reset();reserved=0;busN=0;insN=0;audioN=0;removed=0;dummy=0;hotspots=0;timerReads=0;audioWrites=0;minsp=255
  check(vcs.RunForFrameCount(1,func()(govern.State,error){
   if vcs.CPU.Jammed{return govern.Ending,fmt.Errorf("CPU JAM")}
   q:=vcs.CPU.LastResult
   var b [12]byte;binary.LittleEndian.PutUint16(b[:2],q.Address);binary.LittleEndian.PutUint16(b[2:4],q.InstructionData);b[4]=byte(q.Cycles);b[5]=byte(q.ByteCount);if q.PageFault{b[6]=1};if q.BranchSuccess{b[7]=1};b[8]=byte(vcs.CPU.SP.Address());b[9]=byte(vcs.Mem.Cart.GetBank(0x1000).Number);b[10]=vcs.CPU.Status.Value();if q.Final{b[11]=1};ih.Write(b[:]);insN++
   return govern.Running,nil
  }))
  r=vcs.Mem.RAM.RAM;direction:="centre";if dir==ports.Up{direction="up"}else if dir==ports.Down{direction="down"}
  check(emit.Encode(map[string]any{"frame":f,"raster":tv.GetFrameInfo().TotalScanlines,"mode":r[0],"lives":r[1],"active":r[2],"keeper":r[3],"gates":r[4],"level":r[5],"score":fmt.Sprintf("%02x%02x%02x",r[10],r[9],r[8]),"best":fmt.Sprintf("%02x%02x%02x",r[90],r[89],r[88]),"round":r[6],"dirty":r[7],"variant":r[86],"fire":fire,"select":sel,"reset":reset,"direction":direction,"ram":fmt.Sprintf("%x",r[:91]),"video":dig.Hash(),"bus_hash":fmt.Sprintf("%x",bh.Sum(nil)),"instruction_hash":fmt.Sprintf("%x",ih.Sum(nil)),"audio_hash":fmt.Sprintf("%x",ah.Sum(nil)),"bus_count":busN,"instruction_count":insN,"audio_count":audioN,"removed":removed,"dummy":dummy,"hotspots":hotspots,"timer_reads":timerReads,"audio_writes":audioWrites,"minsp":minsp,"timer":vcs.RIOT.Timer.String(),"schedule_hash":fmt.Sprintf("%x",sh.Sum(nil)),"audio_register_schedule":fmt.Sprintf("%x",arh.Sum(nil)),"reserved_writes":reserved,"timed_audio":fmt.Sprintf("%x",timedAudio.Sum(nil)),"timed_tia":fmt.Sprintf("%x",timedTIA.Sum(nil)),"timed_hotspots":fmt.Sprintf("%x",timedHot.Sum(nil))}))
 }
}
