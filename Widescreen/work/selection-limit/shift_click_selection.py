"""Trial bridge for native Shift-click toggle events and extended selections."""
import struct
class ShiftClicks:
 def __init__(self,base,cd,read,write,groups,events):
  self.base,self.cd,self.read,self.write,self.groups,self.events=base,cd,read,write,groups,events
  self.last=0
 def poll(self,current,mapping):
  event=int.from_bytes(self.read(self.cd+0xf000,8),'little')
  if event==self.last:return
  if int.from_bytes(self.read(self.cd+0xe000,4),'little'):return
  self.last=event
  before=self.read(self.cd+0xf100,96)
  units=self.groups.native_members(before)
  if current and self.read(current+4096+512,96)==before:
   data=current+4096;count=int.from_bytes(self.read(data+72,4),'little')
   if 12<count<=48:
    records=self.read(data+1024,count*16);expanded=[]
    for i in range(count):
     ptr,gen,owner=struct.unpack_from('<QII',records,i*16)
     if ptr not in mapping:break
     unit=(ptr,mapping[ptr],gen,owner)
     if self.groups.live(unit):expanded.append(unit)
    else:units=expanded
  mode=int.from_bytes(self.read(self.cd+0xf020,4),'little')
  target=0
  if mode==1:
   count=int.from_bytes(self.read(self.cd+0xf024,4),'little')
   if not 0<=count<=2048:return
   ptrs=struct.unpack('<'+'Q'*count,self.read(self.cd+0x7040,count*8))
   ids=struct.unpack('<'+'I'*count,self.read(self.cd+0x4040,count*4))
   seen={u[1] for u in units}
   for ptr,uid in zip(ptrs,ids):
    if len(units)>=48:break
    if uid in seen:continue
    gen=self.read(ptr+0xe9,1)[0];owner=self.read(ptr+0x68,1)[0]
    unit=(ptr,uid,gen,owner)
    if self.groups.live(unit):units.append(unit);seen.add(uid)
   action='drag_added'
  else:
   target=int.from_bytes(self.read(self.cd+0xf008,8),'little')
   if target in [u[0] for u in units]:
    units=[u for u in units if u[0]!=target];action='removed'
   else:
    if len(units)>=48:return
    if not int.from_bytes(self.read(self.cd+0xf014,4),'little') or not int.from_bytes(self.read(self.cd+0xf018,4),'little'):return
    uid=int.from_bytes(self.read(self.cd+0xf010,4),'little')
    gen=self.read(target+0xe9,1)[0];owner=self.read(target+0x68,1)[0]
    if owner!=self.read(self.base+0xdd5b5c,1)[0]:return
    unit=(target,uid,gen,owner)
    if not uid or not self.groups.live(unit):return
    units.append(unit);action='added'
  if event!=int.from_bytes(self.read(self.cd+0xf000,8),'little'):return
  records=b''.join(struct.pack('<QIIII',ptr,uid,gen,owner,0) for ptr,uid,gen,owner in units)
  self.write(self.cd+0xe100,records)
  self.write(self.cd+0xe004,struct.pack('<I',len(units)))
  self.write(self.cd+0xe000,struct.pack('<I',1))
  self.events.append({'shift_click':action,'units':len(units),'target':hex(target)})
