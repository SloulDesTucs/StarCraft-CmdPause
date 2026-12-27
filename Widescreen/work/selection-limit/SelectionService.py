"""StarCraft - CmdPause: optional single-player 48-unit drag selection service."""
from pathlib import Path
import ctypes,struct,subprocess,json,sys,time,traceback
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
sys.path.insert(0,str(root.parent/'analysis-deps'))
from keystone import Ks,KS_ARCH_X86,KS_MODE_64

def main():
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--stop',required=True);parser.add_argument('--parent',type=int,required=True);parser.add_argument('--game',type=int,required=True)
 args=parser.parse_args()
 text=subprocess.check_output(['powershell','-NoProfile','-Command',"@(Get-Process StarCraft -ErrorAction SilentlyContinue | ForEach-Object { @{pid=$_.Id;base=$_.MainModule.BaseAddress.ToInt64();version=$_.MainModule.FileVersionInfo.FileVersion} }) | ConvertTo-Json -Compress"],text=True,creationflags=0x08000000)
 ps=json.loads(text or '[]');ps=[ps] if isinstance(ps,dict) else ps
 assert len(ps)==1 and ps[0]['version']=='1.23.10.13515','Exactly one supported game required'
 p=ps[0];assert p['pid']==args.game,'Game process changed';base=p['base'];k=ctypes.WinDLL('kernel32',use_last_error=True)
 k.OpenProcess.restype=ctypes.c_void_p;k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_bool,ctypes.c_ulong]
 k.VirtualAllocEx.restype=ctypes.c_void_p;k.VirtualAllocEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_ulong]
 for name in ['ReadProcessMemory','WriteProcessMemory']:getattr(k,name).argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
 k.VirtualProtectEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_void_p]
 k.FlushInstructionCache.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];k.CloseHandle.argtypes=[ctypes.c_void_p]
 h=k.OpenProcess(0x100438,False,p['pid']);assert h
 def read(a,n):
  b=ctypes.create_string_buffer(n);assert k.ReadProcessMemory(h,a,b,n,None),hex(a);return b.raw
 def write(a,b):assert k.WriteProcessMemory(h,a,b,len(b),None),hex(a)

 from automatic_callbacks import build_capture
 from general_order_callbacks import build_order,templates
 from extended_orders import select_packet
 from selection_circles import build as build_circles
 blocks=[];configs=[];current=None;last_sequence=-1;events=[]
 stop=Path(args.stop)
 k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
 parent=k.OpenProcess(0x100000,False,args.parent);assert parent,'Launcher process unavailable'
 def alloc(size):
  a=k.VirtualAllocEx(h,None,size,0x3000,4);assert a;blocks.append(a);return a
 def executable(a,assembly):
  code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(assembly,a)[0]);assert len(code)<4096
  write(a,code);old=ctypes.c_ulong();assert k.VirtualProtectEx(h,a,4096,0x20,ctypes.byref(old));k.FlushInstructionCache(h,a,len(code))
 def u32(a):return struct.unpack('<I',read(a,4))[0]
 def u64(a):return struct.unpack('<Q',read(a,8))[0]
 def status(state):
  destination=root/'circles-status.json';temporary=root/('circles-status-'+str(p['pid'])+'.tmp')
  temporary.write_text(json.dumps({'status':state,'pid':p['pid'],'groups':len(configs),'events':events[-20:],'circle_calls':circle_calls,'extra_circles':circle_count},indent=2))
  for attempt in range(20):
   try:temporary.replace(destination);break
   except PermissionError:time.sleep(.02)
 circle_calls=0;circle_count=0
 circle_block=alloc(0x3000);circle_data=circle_block+4096;circle_slot=base+0x1067498;circle_original=base+0x305860
 write(circle_data+40,struct.pack('<Q',circle_original));executable(circle_block,build_circles(base,circle_data))
 capture=alloc(0x20000);cd=capture+4096
 from double_click_capture import build_double_capture, build_ctrl_capture, build_shift_capture
 executable(capture,build_shift_capture(base,cd))
 double_frame=alloc(4096);executable(double_frame,build_double_capture(base,cd,circle_block))
 from survivor_recall import build_survivor_recall
 survivor_frame=alloc(4096);executable(survivor_frame,build_survivor_recall(base,cd,double_frame))
 double_slot=base+0x1067460;double_original=base+0x3051e0
 double_hook=alloc(4096)
 executable(double_hook,f'mov r11,{cd}; mov dword ptr [r11+0xd000],3; mov rax,{double_original}; jmp rax')
 drag_slots=[base+0x1067458,base+0x1067470];right=base+0x1067bb8
 original=base+0x3b1490;drag_original=base+0x4172b0
 handler_hits=json.loads((root/'command-handlers.json').read_text())['hits']
 handler_slots=[(base+int(hit['rva'],16),base+int(hit['target'],16)) for hit in handler_hits]
 extra_hooks=[];left_cache={};left_originals={};left=base+0x1067bb0
 try:
  from control_groups import ControlGroups
  control_groups=ControlGroups(base,cd,read,write,p['pid'],events)
  from shift_click_selection import ShiftClicks
  shift_clicks=ShiftClicks(base,cd,read,write,control_groups,events)
  survivor_ack=0
  status('armed')
  while not stop.exists() and k.WaitForSingleObject(parent,0)==0x102 and k.WaitForSingleObject(h,0)==0x102:
   if u64(circle_slot) in (circle_original,circle_block,double_frame):write(circle_slot,struct.pack('<Q',survivor_frame))
   if u64(double_slot)==double_original:write(double_slot,struct.pack('<Q',double_hook))
   write(circle_data+16,struct.pack('<Q',current+4096 if current else 0))
   new_calls=u64(circle_data);new_count=u32(circle_data+24)
   if new_count!=circle_count:
    circle_count=new_count;circle_calls=new_calls;status('tracking')
   else:circle_calls=new_calls
   for slot in drag_slots:
    if u64(slot)==drag_original:write(slot,struct.pack('<Q',capture))
   shift_clicks.poll(current, next((c['member_ids'] for c in configs if c['block']==current), {}))
   control_groups.poll(current, next((c['member_ids'] for c in configs if c['block']==current), {}))
   ack=u32(cd+0xe00c)
   if ack!=survivor_ack:
    survivor_ack=ack;events.append({'survivor_recall_completed':ack,'survivors':u32(cd+0xe008)});status('tracking')
   sequence=u64(cd)
   if sequence and sequence%2==0 and sequence!=last_sequence:
    last_sequence=sequence;current=None
    count=u32(cd+12)
    if 12<count<=2048:
     ids=list(struct.unpack('<'+'I'*count,read(cd+0x4040,count*4)))
     ptrs=list(struct.unpack('<'+'Q'*count,read(cd+0x7040,count*8)))
     snapshot=read(cd+0xc000,96);selected_ptrs=struct.unpack('<12Q',snapshot)
     mapping=dict(zip(ptrs,ids))
     if len(mapping)==count and all(v in mapping for v in selected_ptrs):
      selected=[mapping[v] for v in selected_ptrs]
      ptrs=list(selected_ptrs)+[v for v in ptrs if v not in selected_ptrs][:36]
      ids=[mapping[v] for v in ptrs];count=len(ids)
      extras=[v for v in ids if v not in selected]
      payload=bytearray();offsets=[]
      for i in range(0,len(extras),12):
       payload+=select_packet(extras[i:i+12]);offsets.append(len(payload));payload+=bytes(12)
      payload+=select_packet(selected)
      records=b''.join(struct.pack('<QII',ptr,read(ptr+0xe9,1)[0],read(ptr+0x68,1)[0]) for ptr in ptrs)
      if u64(cd)==sequence and read(base+0x10a1e20,96)==snapshot:
       block=alloc(0x6000);data=block+4096
       write(data+16,struct.pack('<Q',original));write(data+40,struct.pack('<II',len(payload),len(offsets)))
       write(data+56,struct.pack('<QQI',sequence,cd,count));write(data+256,struct.pack('<'+'I'*len(offsets),*offsets))
       write(data+512,snapshot);write(data+1024,records)
       for index,(raw,places) in enumerate(templates(extras,selected)):
        write(data+4096*(index+1),raw);write(data+128+index*32,struct.pack('<'+'I'*(1+len(places)),len(raw),*places))
       executable(block,build_order(base,data))
       current=block;configs.append({'block':block,'data':data,'units':count,'reported':0,'member_ids':dict(zip(ptrs,ids))})
       for target in sorted(set(target for slot,target in handler_slots)):
        other=alloc(0x6000);otherdata=other+4096
        write(otherdata,read(data,0x5000));write(otherdata+16,struct.pack('<Q',target))
        executable(other,build_order(base,otherdata))
        configs.append({'block':other,'data':otherdata,'units':count,'reported':0,'target':hex(target-base)})
        for slot,original_target in handler_slots:
         if original_target==target:extra_hooks.append((slot,target,other,sequence))
       events.append({'group_units':count,'sequence':sequence});status('tracking')
    if current is None:events.append({'group_not_extended':count,'sequence':sequence});status('armed')
   value=u64(right)
   if current and (value==original or value in [c['block'] for c in configs]):
    if value!=current:write(right,struct.pack('<Q',current))
   for slot,target,wrapper,epoch in extra_hooks:
    if epoch==last_sequence:
     value=u64(slot)
     if value==target or value in [c['block'] for c in configs]:
      if value!=wrapper:write(slot,struct.pack('<Q',wrapper))
   if current:
    value=u64(left)
    native=left_originals.get(value,value)
    if base+0x1000<=native<base+0xaad000:
     key=(current,native)
     if key not in left_cache:
      other=alloc(0x6000);otherdata=other+4096
      write(otherdata,read(current+4096,0x5000))
      write(otherdata,bytes(8));write(otherdata+48,bytes(8));write(otherdata+16,struct.pack('<Q',native))
      executable(other,build_order(base,otherdata));left_cache[key]=other;left_originals[other]=native
      source=next(c for c in configs if c['block']==current)
      configs.append({'block':other,'data':otherdata,'units':source['units'],'reported':0,'target':'left:'+hex(native-base)})
     wrapper=left_cache[key]
     if value!=wrapper and u64(left)==value:write(left,struct.pack('<Q',wrapper))
   if u32(base+0x106d748)!=3:
    for c in configs:write(c['data']+52,struct.pack('<I',1))
    current=None
   for c in configs:
    completed=u32(c['data']+4)
    if completed!=c['reported']:
     events.append({'orders_forwarded':completed,'group_units':c['units'],'paused':read(base+0x1067d0c,1)[0],'target':c.get('target','right')});c['reported']=completed;status('tracking')
   time.sleep(.01)
 finally:
  try:
   write(circle_data+16,struct.pack('<Q',0));cleanup_deadline=time.monotonic()+2
   while time.monotonic()<cleanup_deadline and (u64(circle_data+8)!=0 or u32(circle_data+24)!=0):time.sleep(.02)
   if u64(circle_data+8)==0 and u32(circle_data+24)==0 and u64(circle_slot) in (circle_block,double_frame,survivor_frame):
    write(circle_slot,struct.pack('<Q',circle_original))
   circle_calls=u64(circle_data);circle_count=u32(circle_data+24)
  except AssertionError:pass
  try:
   if u64(double_slot)==double_hook:write(double_slot,struct.pack('<Q',double_original))
  except AssertionError:pass
  for slot in drag_slots:
   try:
    if u64(slot)==capture:write(slot,struct.pack('<Q',drag_original))
   except AssertionError:pass
  try:
   if u64(right) in [c['block'] for c in configs]:write(right,struct.pack('<Q',original))
  except AssertionError:pass
  for slot,target,wrapper,epoch in extra_hooks:
   try:
    if u64(slot)==wrapper:write(slot,struct.pack('<Q',target))
   except AssertionError:pass
  try:
   value=u64(left)
   if value in left_originals:write(left,struct.pack('<Q',left_originals[value]))
  except AssertionError:pass
  k.CloseHandle(h);k.CloseHandle(parent);status('stopped')
if __name__=='__main__':
 try:main()
 except Exception:
  (root/'circles-error.txt').write_text(traceback.format_exc());sys.exit(1)
