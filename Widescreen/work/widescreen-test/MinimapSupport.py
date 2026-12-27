import ctypes,struct,time,json,sys,subprocess
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from keystone import *
k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=ctypes.c_void_p;k.VirtualAllocEx.restype=ctypes.c_void_p;k.VirtualAllocEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_ulong]
for f in ['ReadProcessMemory','WriteProcessMemory']:getattr(k,f).argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
k.VirtualProtectEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_void_p];k.FlushInstructionCache.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t]
processes=json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',"@(Get-Process StarCraft -ErrorAction SilentlyContinue | ForEach-Object { @{ pid=$_.Id; base=$_.MainModule.BaseAddress.ToInt64(); version=$_.MainModule.FileVersionInfo.FileVersion } }) | ConvertTo-Json -Compress"],text=True,creationflags=0x08000000) or '[]')
if isinstance(processes,dict):processes=[processes]
assert len(processes)==1,'Exactly one running StarCraft process required'
process=processes[0]
assert process['version']=='1.23.10.13515','Unsupported game build'
h=k.OpenProcess(0x438,False,process['pid']);assert h,'Cannot open StarCraft'
def r(a,n):
 b=ctypes.create_string_buffer(n);assert k.ReadProcessMemory(h,a,b,n,None);return b.raw
def w(a,b):assert k.WriteProcessMemory(h,a,b,len(b),None)
def q(a):return struct.unpack('<Q',r(a,8))[0]
base=process['base']


import hashlib
here=Path(__file__).resolve().parent
spec=json.loads((here/'minimap-relocations.json').read_text())
original=base+spec['start'];source=r(original,spec['size'])
assert hashlib.sha256(source).hexdigest()==spec['sha256'],'Minimap handler does not match supported build'
block=0
for delta in range(0x20000000,0x60000000,0x10000):
 block=k.VirtualAllocEx(h,base+delta,16384,0x3000,4)
 if block:break
assert block,'No nearby allocation for minimap handler'
wrapper=block+4096
asm=(here/'minimap-clip.asm').read_text()
import re
asm=re.sub(r'\{base(?:\+(0x[0-9a-f]+))?\}',lambda m:str(base+(int(m[1],16) if m[1] else 0)),asm)
w(wrapper,bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(asm)[0]))
code=bytearray(source)
for fix in spec['relocations']:
 if fix['kind']=='table':value=block+0x320-base
 else:
  target=base+fix['target']
  if fix['kind']=='branch':
   if spec['start']<=fix['target']<spec['start']+0x320:target=block+fix['target']-spec['start']
   elif fix['target']==0x36ed40:target=wrapper
  value=target-(block+fix['end'])
 struct.pack_into('<b' if fix['size']==1 else '<i',code,fix['offset'],value)
for off in range(0x320,0x350,4):
 target=struct.unpack_from('<I',code,off)[0]
 assert spec['start']<=target<spec['start']+0x320
 struct.pack_into('<I',code,off,block-base+target-spec['start'])
w(block,bytes(code));old=ctypes.c_ulong()
assert k.VirtualProtectEx(h,block,8192,0x20,ctypes.byref(old));k.FlushInstructionCache(h,block,8192)
k.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
def alive():
 code=ctypes.c_ulong();return bool(k.GetExitCodeProcess(h,ctypes.byref(code))) and code.value==259
sys.path.insert(0,str(here))

last=0
while alive():
 try:
  if struct.unpack('<I',r(base+0x106d748,4))[0]==3:
   control=q(base+0x106ffb8)
   if control and q(control+0x60)==original:
    w(control+0x60,struct.pack('<Q',block))
    if control!=last:print('Adaptive minimap click/drag boundary active',flush=True)
    last=control
 except AssertionError:
  if alive():raise
 time.sleep(.1)
print('Game closed; minimap hook released with process',flush=True)
