import ctypes,struct,time,json,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis-deps'))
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




from CursorBoundarySupport import install
install(k,h,base,r,w,q,process['pid'])
root=q(base+0xE7E4A8);mouse=q(root);vt=q(mouse);original=q(vt+0xA8)
assert original==base+0x22EE30,'Unexpected menu mouse getter'
block=k.VirtualAllocEx(h,None,16384,0x3000,4);assert block
data=block+4096
asm=f"""mov r11,{base}
cmp dword ptr [r11+0x106d748],4
jne native
push rbx
sub rsp,0x30
mov rbx,{data}
lea rcx,[rsp+0x20]
mov rax,{base+0x6061b0}
call rax
mov r11,{base}
mov ecx,[r11+0x12dbd28]
test ecx,ecx
jle failed
mov eax,[rsp+0x20]
imul eax,eax,640
cdq
idiv ecx
mov [rbx],eax
mov ecx,[r11+0x12dbd2c]
test ecx,ecx
jle failed
mov eax,[rsp+0x24]
imul eax,eax,480
cdq
idiv ecx
mov [rbx+4],eax
mov rax,rbx
add rsp,0x30
pop rbx
ret
failed:
mov rax,rbx
add rsp,0x30
pop rbx
ret
native:
mov rax,{original}
jmp rax
"""
code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(asm)[0]);w(block,code)
w(block+8192,r(vt-8,520));w(block+8200+0xA8,struct.pack('<Q',block))
old=ctypes.c_ulong();assert k.VirtualProtectEx(h,block,4096,0x20,ctypes.byref(old));k.FlushInstructionCache(h,block,len(code))
w(mouse,struct.pack('<Q',block+8200))
print('Menu cursor boundary and coordinates corrected',flush=True)

# Refresh a boundary established before our forwarding hook was installed.
# Later focus changes use the process-local hook; no focus switch is needed.
u=ctypes.WinDLL('user32',use_last_error=True)
u.SetProcessDPIAware()
class Rect(ctypes.Structure):
 _fields_=[('left',ctypes.c_long),('top',ctypes.c_long),('right',ctypes.c_long),('bottom',ctypes.c_long)]
class Point(ctypes.Structure):
 _fields_=[('x',ctypes.c_long),('y',ctypes.c_long)]
u.GetForegroundWindow.restype=ctypes.c_void_p
u.GetClientRect.argtypes=[ctypes.c_void_p,ctypes.POINTER(Rect)]
u.ClientToScreen.argtypes=[ctypes.c_void_p,ctypes.POINTER(Point)]
u.GetClipCursor.argtypes=[ctypes.POINTER(Rect)]
u.ClipCursor.argtypes=[ctypes.POINTER(Rect)]
hwnd=q(base+0x10B6DB8)
client=Rect();origin=Point();current=Rect()
if u.GetForegroundWindow()==hwnd and u.GetClientRect(hwnd,ctypes.byref(client)) and u.ClientToScreen(hwnd,ctypes.byref(origin)) and u.GetClipCursor(ctypes.byref(current)):
 width=client.right-client.left;height=client.bottom-client.top
 margin=(3*width-4*height)//6
 # Only replace StarCraft's full-height, centered classic viewport constraint.
 if margin>0 and abs(current.left-origin.x-margin)<=1 and abs(current.right-origin.x-width+margin)<=1 and current.top==origin.y and current.bottom==origin.y+height:
  full=Rect(origin.x,origin.y,origin.x+width,origin.y+height)
  if not u.ClipCursor(ctypes.byref(full)):raise ctypes.WinError(ctypes.get_last_error())
  print('Initial menu cursor boundary refreshed',flush=True)
