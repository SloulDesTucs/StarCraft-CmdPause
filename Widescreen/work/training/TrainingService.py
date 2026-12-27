"""StarCraft - CmdPause: accept native training orders while simulation is held."""
import ctypes, json, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--game',type=int,required=True)
parser.add_argument('--parent',type=int,required=True)
parser.add_argument('--stop',required=True)
args=parser.parse_args()
stop=Path(args.stop)

raw = subprocess.check_output([
    'powershell', '-NoProfile', '-Command',
    "@(Get-Process StarCraft -ErrorAction SilentlyContinue | ForEach-Object { "
    "@{pid=$_.Id;base=$_.MainModule.BaseAddress.ToInt64();version=$_.MainModule.FileVersionInfo.FileVersion} }) | ConvertTo-Json -Compress"
], text=True, creationflags=0x08000000).strip()
processes = json.loads(raw or '[]')
if isinstance(processes, dict):
    processes = [processes]
assert len(processes) == 1, 'Exactly one StarCraft process is required.'
p = processes[0]
assert p['pid']==args.game, 'Game process changed'
assert p['version'] == '1.23.10.13515', 'Unsupported StarCraft version.'

k = ctypes.WinDLL('kernel32', use_last_error=True)
k.OpenProcess.restype = ctypes.c_void_p
k.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
k.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                ctypes.c_void_p, ctypes.c_size_t,
                                ctypes.POINTER(ctypes.c_size_t)]
k.CloseHandle.argtypes = [ctypes.c_void_p]
h = k.OpenProcess(0x100438, 0, p['pid'])
assert h, 'Read-only access to StarCraft was denied.'
base = p['base']

def read(address, size):
    buf = ctypes.create_string_buffer(size)
    transferred = ctypes.c_size_t()
    ok = k.ReadProcessMemory(h, address, buf, size, ctypes.byref(transferred))
    if not ok or transferred.value != size:
        raise OSError(ctypes.get_last_error(), 'Memory read failed')
    return buf.raw

def snapshot():
    return {
        'state': int.from_bytes(read(base + 0x106D748, 4), 'little'),
        'menu': int.from_bytes(read(base + 0xE7FA7C, 4), 'little'),
        'hold': read(base + 0x1067D0C, 1)[0],
        'deadline': int.from_bytes(read(base + 0x1067D08, 4), 'little'),
    }



import struct,traceback
sys.path[:0]=[str(ROOT),str(ROOT.parent/'analysis-deps')]
from keystone import Ks,KS_ARCH_X86,KS_MODE_64
from training_callback import build
from cancel_queue_event import build as build_event, queue_slots
from research_callback import build as build_research, build_event as build_research_event
k.VirtualAllocEx.restype=ctypes.c_void_p
k.VirtualAllocEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_ulong]
k.WriteProcessMemory.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
k.VirtualProtectEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_void_p]
k.FlushInstructionCache.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t]
def write(a,b):
 assert k.WriteProcessMemory(h,a,b,len(b),None),hex(a)
def u64(a):return int.from_bytes(read(a,8),'little')

k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
parent=k.OpenProcess(0x100000,0,args.parent)
assert parent,'Launcher is unavailable'
configs=[(3840576, [14514000, 14514032, 14514064, 14514160, 14514192, 14514224, 14514256, 14514352, 14514384, 14514416, 14514448, 14518992, 14519312, 14519472, 14519536, 14519568, 14519600, 14519824, 14519888, 14519920, 14520592, 14520656, 14520688, 14520720, 14520752, 14522256, 14523896, 14542320], False, 'e92b0ffdff'), (3842288, [14514128, 14514320, 14514512, 14519216, 14519344, 14519728, 14520080, 14520912, 14522416, 14523848, 14542384, 14543888, 14544112], True, 'e90b4cfdff')]
research_configs=[(48, 3841696, [14514736, 14514768, 14514832, 14514864, 14515216, 14515344, 14515376, 14520208, 14520272, 14520976, 14521328, 14521360, 14521520, 14521840, 14521872, 14521904, 14522064, 14522096, 14524008, 14540560, 14540720, 14541008, 14541680, 14541776, 14541808, 14541936, 14541968], 'e9bb3ffdff'), (49, 3840640, [14514928, 14515312, 14515440, 14520464, 14521040, 14521456, 14521584, 14521968, 14522160, 14524024, 14540624, 14540880, 14541136, 14541744, 14541872, 14542032], 'e94b58fdff'), (50, 3843120, [14514544, 14514608, 14514640, 14514672, 14514800, 14514896, 14514992, 14515024, 14515056, 14515120, 14515152, 14515184, 14515248, 14515408, 14515504, 14515536, 14515568, 14515664, 14515696, 14520304, 14521008, 14521136, 14521200, 14521392, 14521424, 14521552, 14521648, 14521680, 14521712, 14521744, 14521808, 14521936, 14522032, 14522128, 14523992, 14540752, 14540784, 14540816, 14541040, 14541072, 14541104, 14541232, 14541264, 14541360, 14541392, 14541456, 14541488, 14541616, 14541648, 14541840, 14542000, 14542096, 14542128, 14542160, 14542224, 14542256], 'e98b50fdff'), (51, 3840656, [14514576, 14514704, 14514960, 14515088, 14515280, 14515472, 14515600, 14515728, 14520112, 14520528, 14521072, 14521296, 14521488, 14521616, 14521776, 14522000, 14522192, 14535512, 14540912, 14541168, 14541328, 14541424, 14541520, 14541712, 14541904, 14542064, 14542192, 14542288], 'e9cb58fdff')]
hooks=[];callbacks=[];queue_wrapper=0;research_wrapper=0
try:
 # Validate both native entry points before modifying any callback table.
 for target,slots,is_cancel,signature in configs:
  assert read(base+target,5)==bytes.fromhex(signature), 'Training callback does not match the supported game'
 for opcode,target,slots,signature in research_configs:
  assert read(base+target,5)==bytes.fromhex(signature), 'Research callback does not match the supported game'
 for target,slots,is_cancel,signature in configs:
  block=k.VirtualAllocEx(h,None,0x3000,0x3000,4);assert block
  data=block+4096;original=base+target
  write(data+16,struct.pack('<Q',original))
  code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(build(base,data,cancel=is_cancel),block)[0]);assert len(code)<4096
  write(block,code)
  if is_cancel:
   queue_wrapper=block+2048
   event_code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(build_event(base,block),queue_wrapper)[0]);assert len(event_code)<2048
   write(queue_wrapper,event_code)
  old=ctypes.c_ulong();assert k.VirtualProtectEx(h,block,4096,0x20,ctypes.byref(old))
  k.FlushInstructionCache(h,block,len(code))
  callbacks.append((original,slots,block))
 research_entries={}
 for opcode,target,slots,signature in research_configs:
  block=k.VirtualAllocEx(h,None,0x3000,0x3000,4);assert block
  data=block+4096;original=base+target
  write(data+16,struct.pack('<Q',original))
  code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(build_research(base,data,opcode),block)[0]);assert len(code)<4096
  write(block,code)
  old=ctypes.c_ulong();assert k.VirtualProtectEx(h,block,4096,0x20,ctypes.byref(old))
  k.FlushInstructionCache(h,block,len(code))
  research_entries[opcode]=block
  callbacks.append((original,slots,block))
 research_wrapper=k.VirtualAllocEx(h,None,4096,0x3000,4);assert research_wrapper
 code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(build_research_event(base,research_entries[0x31],research_entries[0x33]),research_wrapper)[0]);assert len(code)<4096
 write(research_wrapper,code)
 old=ctypes.c_ulong();assert k.VirtualProtectEx(h,research_wrapper,4096,0x20,ctypes.byref(old))
 k.FlushInstructionCache(h,research_wrapper,len(code))
 while not stop.exists() and k.WaitForSingleObject(parent,0)==0x102 and k.WaitForSingleObject(h,0)==0x102:
  for original,slots,block in callbacks:
   for rva in slots:
    slot=base+rva
    if u64(slot)==original:
     write(slot,struct.pack('<Q',block))
     entry=(slot,original,block)
     if entry not in hooks:hooks.append(entry)
  if queue_wrapper and int.from_bytes(read(base+0x106d748,4),'little')==3:
   for slot in queue_slots(read,base,{base+0x3f1ef0}):
    # Recheck ownership after traversing, in case the HUD was rebuilt.
    if u64(slot)!=base+0x3f1ef0:continue
    write(slot,struct.pack('<Q',queue_wrapper))
    entry=(slot,base+0x3f1ef0,queue_wrapper)
    if entry not in hooks:hooks.append(entry)
  if research_wrapper and int.from_bytes(read(base+0x106d748,4),'little')==3:
   for slot in queue_slots(read,base,{base+0x3f1ef0},(15,)):
    if u64(slot)!=base+0x3f1ef0:continue
    write(slot,struct.pack('<Q',research_wrapper))
    entry=(slot,base+0x3f1ef0,research_wrapper)
    if entry not in hooks:hooks.append(entry)
  time.sleep(.1)
except Exception:
 (ROOT/'training-error.txt').write_text(traceback.format_exc())
 sys.exit(1)
finally:
 # Restore only callbacks still owned by this service. Keep allocated code alive
 # until game exit so an already executing callback can return safely.
 for slot,original,block in hooks:
  try:
   if u64(slot)==block:write(slot,struct.pack('<Q',original))
  except (OSError,AssertionError):pass
 k.CloseHandle(parent)
 k.CloseHandle(h)
