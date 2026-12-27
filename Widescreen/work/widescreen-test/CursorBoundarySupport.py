"""Process-local ClipCursor forwarding fix; never changes Windows or game files."""
import ctypes,struct,subprocess,json
from pathlib import Path
from keystone import Ks,KS_ARCH_X86,KS_MODE_64

def install(k,h,base,r,w,q,pid):
 u=ctypes.WinDLL('user32')
 k.GetModuleHandleW.argtypes=[ctypes.c_wchar_p];k.GetModuleHandleW.restype=ctypes.c_void_p
 local_base=k.GetModuleHandleW('user32.dll')
 info=json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',f'$p=Get-Process -Id {pid}; @{{hwnd=$p.MainWindowHandle.ToInt64(); user32=($p.Modules | Where-Object ModuleName -eq user32.dll).BaseAddress.ToInt64()}} | ConvertTo-Json -Compress'],text=True,creationflags=0x08000000))
 assert info['hwnd'] and info['user32'],'Game window or user32 unavailable'
 def remote(fn):return info['user32']+ctypes.cast(getattr(u,fn),ctypes.c_void_p).value-local_base
 a=remote('ClipCursor')
 assert r(a,2)==b'\xff\x25','Unsupported Windows ClipCursor forwarding layout'
 slot=a+6+struct.unpack('<i',r(a+2,4))[0]
 assert slot%8==0,'Unaligned ClipCursor forwarding slot'
 original=q(slot)
 assert original,'Empty ClipCursor forwarding slot'
 block=k.VirtualAllocEx(h,None,4096,0x3000,4);assert block,'Cursor boundary allocation failed'
 asm=Path(__file__).with_name('cursor-boundary.asm').read_text().format(base=base,hwnd=info['hwnd'],clientToScreen=remote('ClientToScreen'),original=original)
 code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(asm)[0]);assert len(code)<4096
 w(block,code);old=ctypes.c_ulong()
 assert k.VirtualProtectEx(h,block,4096,0x20,ctypes.byref(old))
 assert k.FlushInstructionCache(h,block,len(code))
 assert k.VirtualProtectEx(h,slot,8,4,ctypes.byref(old)),'Cannot update process-local cursor forwarding'
 try:
  assert q(slot)==original,'Cursor forwarding changed during installation'
  w(slot,struct.pack('<Q',block))
 finally:
  assert k.VirtualProtectEx(h,slot,8,old.value,ctypes.byref(ctypes.c_ulong()))
 assert q(slot)==block,'Cursor forwarding verification failed'
 print('Command and selection cursor boundaries corrected',flush=True)
 # The allocation remains valid until process exit, including helper failure.
 return block
