package main
import (
 "fmt"
 "os"
 "crypto/sha256"
 "encoding/json"
 "strconv"
 "github.com/jetsetilly/gopher2600/cartridgeloader"
 "github.com/jetsetilly/gopher2600/debugger/govern"
 "github.com/jetsetilly/gopher2600/digest"
 "github.com/jetsetilly/gopher2600/environment"
 "github.com/jetsetilly/gopher2600/hardware"
 "github.com/jetsetilly/gopher2600/hardware/memory"
 "github.com/jetsetilly/gopher2600/hardware/television"
 "github.com/jetsetilly/gopher2600/setup"
)
func check(e error){if e!=nil{panic(e)}}
func main(){
 rom:=os.Args[1];raw,e:=os.ReadFile(rom);check(e)
 if fmt.Sprintf("%x",sha256.Sum256(raw))!=os.Args[2]{panic("wrong ROM")}
 initial,e:=strconv.Atoi(os.Args[3]);check(e)
 tv,e:=television.NewTelevision("NTSC");check(e);defer tv.End();tv.SetFPSLimit(false)
 dig,e:=digest.NewVideo(tv);check(e)
 vcs,e:=hardware.NewVCS(environment.MainEmulation,tv,nil,nil);check(e);vcs.Env.Normalise()
 loader,e:=cartridgeloader.NewLoaderFromFilename(rom,"F6","AUTO",nil);check(e);defer loader.Close();check(setup.AttachCartridge(vcs,loader,nil))
 check(vcs.Mem.Cart.SetBank(os.Args[3]))
 if vcs.Mem.Cart.GetBank(0x1000).Number!=initial{panic("initial bank selection failed")}
 type event struct{Addr uint16;Value uint8;Bank int;Write bool}
 pre:=[]event{};count:=0
 memory.VerificationBusHook=func(addr uint16,data uint8,write bool){if count<32{pre=append(pre,event{addr,data,vcs.Mem.Cart.GetBank(0x1000).Number,write})};count++}
 // Actual Gopher CPU reset reads its ROM reset vector; not a forced PC or patched ROM.
 check(vcs.CPU.Reset(nil))
 if vcs.CPU.PC.Address()!=0xffc0{panic("wrong reset vector")}
 emit:=json.NewEncoder(os.Stdout);check(emit.Encode(map[string]any{"initial":initial,"reset_pc":vcs.CPU.PC.Address(),"bank":vcs.Mem.Cart.GetBank(0x1000).Number}))
 for i:=0;i<12;i++{
  check(vcs.RunForFrameCount(1,func()(govern.State,error){if vcs.CPU.Jammed{return govern.Ending,fmt.Errorf("CPU JAM")};return govern.Running,nil}))
  r:=vcs.Mem.RAM.RAM
  check(emit.Encode(map[string]any{"frame":i,"bank":vcs.Mem.Cart.GetBank(0x1000).Number,"raster":tv.GetFrameInfo().TotalScanlines,"ram":fmt.Sprintf("%x",r[:91]),"video":dig.Hash()}))
 }
 check(emit.Encode(map[string]any{"startup_bus":pre,"observed_bus_count":count}))
}
