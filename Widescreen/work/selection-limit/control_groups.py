"""Extended control-group bookkeeping, gated by native recall."""
import ctypes,struct,time

class ControlGroups:
 def __init__(self,base,cd,read,write,pid,events):
  self.base,self.cd,self.read,self.write,self.pid,self.events=base,cd,read,write,pid,events
  self.groups={};self.keys=set();self.pending=None
  self.u=ctypes.WinDLL('user32',use_last_error=True)
  self.u.GetAsyncKeyState.argtypes=[ctypes.c_int];self.u.GetAsyncKeyState.restype=ctypes.c_short
  self.u.GetForegroundWindow.restype=ctypes.c_void_p
  self.u.GetWindowThreadProcessId.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)]
 def down(self,key):return bool(self.u.GetAsyncKeyState(key)&0x8000)
 def live(self,unit):
  ptr,uid,generation,owner=unit
  try:
   return (self.read(ptr+0xe9,1)[0]==generation and self.read(ptr+0x68,1)[0]==owner
           and int.from_bytes(self.read(ptr+0x10,4),'little',signed=True)>0
           and int.from_bytes(self.read(ptr+0x18,8),'little')!=0 and self.read(ptr+0x69,1)!=b'\0')
  except AssertionError:return False
 def native_members(self,snapshot):
  pool=int.from_bytes(self.read(self.base+0xe78060,8),'little')
  capacity=int.from_bytes(self.read(self.base+0xe7e024,4),'little')
  units=[]
  for ptr in struct.unpack('<12Q',snapshot):
   if not ptr:continue
   delta=ptr-pool
   if delta<0 or delta%0x1e8:continue
   index=delta//0x1e8+1
   if not 0<index<=capacity:continue
   generation=self.read(ptr+0xe9,1)[0];owner=self.read(ptr+0x68,1)[0]
   uid=index|(generation<<(13 if capacity>1700 else 11))
   unit=(ptr,uid,generation,owner)
   if self.live(unit):units.append(unit)
  return units
 def selected_members(self,current,mapping,snapshot):
  if current:
   data=current+4096
   if self.read(data+512,96)==snapshot and self.read(data+52,4)==bytes(4):
    count=int.from_bytes(self.read(data+72,4),'little')
    if 12<count<=48:
     records=self.read(data+1024,count*16);units=[]
     for i in range(count):
      ptr,generation,owner=struct.unpack_from('<QII',records,i*16)
      if ptr not in mapping:return self.native_members(snapshot)
      unit=(ptr,mapping[ptr],generation,owner)
      if self.live(unit):units.append(unit)
     return units
  return self.native_members(snapshot)
 def poll(self,current,mapping):
  held={v for v in range(0x30,0x3a) if self.down(v)};fresh=held-self.keys;self.keys=held
  state=int.from_bytes(self.read(self.base+0x106d748,4),'little')
  if state!=3:
   self.groups.clear();self.pending=None;return
  process=ctypes.c_ulong();self.u.GetWindowThreadProcessId(self.u.GetForegroundWindow(),ctypes.byref(process))
  if process.value!=self.pid or self.read(self.base+0x106fe28,1)!=b'\0' or int.from_bytes(self.read(self.base+0xe7fa7c,4),'little'):
   self.pending=None;return
  snapshot=self.read(self.base+0x10a1e20,96)
  for key in fresh:
   if self.down(0x12):continue
   if self.down(0x10) or self.down(0x11):
    self.pending=None
    units=self.selected_members(current,mapping,snapshot)
    if self.down(0x11):
     self.groups[key]=units
     self.events.append({'control_group_saved':chr(key),'units':len(units)})
    else:
     prior=[u for u in self.groups.get(key,[]) if self.live(u)]
     merged=[];seen=set()
     for unit in prior+units:
      if unit[1] not in seen:
       seen.add(unit[1]);merged.append(unit)
      if len(merged)==48:break
     self.groups[key]=merged
     self.events.append({'control_group_added':chr(key),'units':len(merged),'added':len(merged)-len(prior)})
   elif key in self.groups:self.pending=(key,time.monotonic()+.12,time.monotonic()+1)
  if not self.pending:return
  key,ready,expires=self.pending
  if time.monotonic()<ready:return
  if time.monotonic()>expires:self.pending=None;return
  if int.from_bytes(self.read(self.cd+0xe000,4),'little'):return
  units=self.groups[key]
  self.pending=None
  records=b''.join(struct.pack('<QIIII',ptr,uid,generation,owner,0) for ptr,uid,generation,owner in units)
  self.write(self.cd+0xe100,records)
  self.write(self.cd+0xe004,struct.pack('<I',len(units)))
  self.write(self.cd+0xe000,struct.pack('<I',1))
  self.events.append({'control_group_recall_requested':chr(key),'stored_units':len(units)})
