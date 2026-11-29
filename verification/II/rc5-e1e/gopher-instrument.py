from pathlib import Path
p=Path("hardware/memory/memory.go")
s=p.read_text()
s=s.replace("func (mem *Memory) Read(address uint16) (uint8, error) {","var VerificationBusHook func(uint16,uint8,bool)\n\nfunc (mem *Memory) Read(address uint16) (uint8, error) {",1)
needle="mem.LastCPUData = data\n\n\treturn data, err";assert s.count(needle)==1
s=s.replace(needle,"mem.LastCPUData = data\n\tif VerificationBusHook != nil { VerificationBusHook(address,data,false) }\n\n\treturn data, err")
needle="mem.LastCPUData = data\n\n\treturn area.Write(ma, data)";assert s.count(needle)==1
s=s.replace(needle,"mem.LastCPUData = data\n\tif VerificationBusHook != nil { VerificationBusHook(address,data,true) }\n\n\treturn area.Write(ma, data)")
p.write_text(s)
p=Path("hardware/television/television.go");s=p.read_text()
needle="func (tv *Television) AudioSignal(sig signal.AudioSignalAttributes) {";assert s.count(needle)==1
s=s.replace(needle,"var VerificationAudioHook func(signal.AudioSignalAttributes)\n\n"+needle+"\n\tif VerificationAudioHook != nil { VerificationAudioHook(sig) }")
p.write_text(s)
