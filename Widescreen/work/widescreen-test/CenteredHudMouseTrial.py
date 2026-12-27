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
root=q(base+0xE7E4A8);mouse=q(root);mvt=q(mouse);menu_getter=q(mvt+0xA8)
assert r(menu_getter,2)==b"\x49\xbb", "Menu mouse support is not installed"
assert r(base+0x22EE30,8)==bytes.fromhex('48 8d 81 40 01 00 00 c3'),'Unexpected mouse getter'
block=k.VirtualAllocEx(h,None,16384,0x3000,4);assert block;data=block+4096
# Maintain the full cursor boundary even over the HUD. Only coordinate remapping
# is battlefield-only; the raw Y guard below preserves native HUD hit testing.
asm=f"""lea rax,[rcx+0x140]
mov r11,{data}
mov r10,[r11+24]
cmp dword ptr [r10],4
je main_menu
cmp dword ptr [r10],3
jne done
mov r10,[r11+8]
cmp dword ptr [r10],0
jne resetclip
mov r10,[r11+16]
cmp dword ptr [r10],640
jb done
push rbx
push rcx
push rdx
push r8
push r9
push r10
push r11
sub rsp,0xa0
mov rbx,r11
mov [rsp+0x90],rax
movdqu [rsp+0x30],xmm0
movdqu [rsp+0x40],xmm1
movdqu [rsp+0x50],xmm2
movdqu [rsp+0x60],xmm3
movdqu [rsp+0x70],xmm4
movdqu [rsp+0x80],xmm5
call qword ptr [rbx+104]
cmp rax,[rbx+112]
jne fallback
inc dword ptr [rbx+96]
mov r10,[rbx+48]
cmp dword ptr [r10+8],0
jle fallback
cmp dword ptr [r10+12],0
jle fallback
mov qword ptr [rsp+0x20],0
mov rax,[r10+8]
mov [rsp+0x28],rax
lea rcx,[rsp+0x20]
call qword ptr [rbx+56]
clipped:
lea rcx,[rsp+0x20]
call qword ptr [rbx+40]
mov r10,[rbx+48]
mov ecx,[r10+8]
test ecx,ecx
jle fallback
mov r9d,[r10+12]
test r9d,r9d
jle fallback
mov rax,[rsp+0x20]
mov [rbx+80],rax
mov eax,[rsp+0x24]
imul eax,eax,480
cdq
idiv r9d

mov [rbx+260],eax
mov r10,[rsp+0x90]
mov rax,[r10]
mov [rbx+72],rax
mov eax,[rsp+0x20]
mov r11,[rbx+16]
imul eax,dword ptr [r11]
cdq
idiv ecx
xor edx,edx
test eax,eax
cmovs eax,edx
mov r11,[rbx+16]
mov edx,[r11]
dec edx
cmp eax,edx
cmovg eax,edx
mov [r10],eax
mov edx,[rbx+260]
mov [r10+4],edx
mov r10,[rbx+32]
cmp byte ptr [r10+0x106fe28],0
jne menu_coords
mov r10,[rbx+16]
mov r8d,[r10]
mov r10,[rsp+0xd8]
sub r10,[rbx+32]
cmp r10,0x30573b
je validation_coords
cmp r10,0x2f183e
je drag_event_coords
cmp r10,0x2f1852
je drag_event_coords
cmp r10,0x2f18bf
je drag_event_coords
cmp r10,0x2f18d3
jne selection_check_done
drag_event_coords:
mov r11,[rbx+32]
cmp byte ptr [r11+0x10b0d18],0
jne calculate
selection_check_done:
cmp r10,0x2f183e
je dispatch_coords
cmp r10,0x2f1852
je dispatch_coords
cmp r10,0x2f18bf
je dispatch_coords
cmp r10,0x2f18d3
jne world_caller_checks
dispatch_coords:
cmp dword ptr [rbx+260],316
jae hud_inverse
world_caller_checks:
cmp r10,0x2f183e
je calculate
cmp r10,0x2f1852
je calculate
cmp r10,0x2f18bf
je calculate
cmp r10,0x2f18d3
je calculate
cmp r10,0x2f0f21
je caller
cmp r10,0x2f0f41
jne calculate
caller:
mov r10,[rsp+0x108]
sub r10,[rbx+32]
cmp r10,0x641d95
je ui_coords
cmp r10,0x641d9f
je ui_coords
cmp r10,0x62a818
je ui_coords
cmp r10,0x62a822
je ui_coords
cmp r10,0x62ab6a
je ui_coords
cmp r10,0x62ab74
je ui_coords
cmp r10,0x62a891
je ui_coords
cmp r10,0x62a89b
je ui_coords
cmp r10,0x62986e
je ui_coords
cmp r10,0x629878
je ui_coords
cmp r10,0x62a615
je ui_coords
cmp r10,0x62a61f
je ui_coords
cmp r10,0x3eea4d
je ui_coords
cmp r10,0x3eea57
je ui_coords
cmp r10,0x3f2b2d
je ui_coords
cmp r10,0x3f2b37
je ui_coords
cmp r10,0x2332df
je click_packet_coords
cmp r10,0x2332ec
je click_packet_coords
cmp r10,0x233367
je click_packet_coords
cmp r10,0x233374
je click_packet_coords
cmp r10,0x2335c8
je click_packet_coords
cmp r10,0x2335d2
je click_packet_coords
cmp r10,0x2cd450
je ui_coords
cmp r10,0x2cd466
je ui_coords
cmp r10,0x2cb5fc
je validation_coords
cmp r10,0x2cb603
je validation_coords
cmp r10,0x2cb4d0
jb calculate
cmp r10,0x2cb630
jae calculate
jmp ui_coords
click_packet_coords:
cmp dword ptr [rbx+260],316
jb calculate
cmp dword ptr [rbx+260],374
jae hud_inverse
cvtsi2ss xmm0,dword ptr [rsp+0x20]
cvtsi2ss xmm1,r9d
mov eax,480
cvtsi2ss xmm2,eax
divss xmm2,xmm1
mulss xmm0,xmm2
ucomiss xmm0,[rbx+520]
jbe hud_inverse
cvtsi2ss xmm1,ecx
mulss xmm1,xmm2
subss xmm1,[rbx+512]
addss xmm1,[rbx+532]
ucomiss xmm0,xmm1
jae hud_inverse
jmp calculate
ui_coords:
cmp dword ptr [rbx+260],316
jae hud_inverse
menu_coords:
mov eax,[rsp+0x20]
add eax,eax
sub eax,ecx
imul eax,eax,240
cdq
idiv r9d
add eax,320
jmp store_point
hud_inverse:
cvtsi2ss xmm0,dword ptr [rsp+0x20]
cvtsi2ss xmm1,r9d
mov eax,480
cvtsi2ss xmm2,eax
divss xmm2,xmm1
mulss xmm0,xmm2
cvtsi2ss xmm1,ecx
mulss xmm1,xmm2
subss xmm1,[rbx+512]
ucomiss xmm0,[rbx+520]
jbe hud_ready
movss xmm3,[rbx+524]
addss xmm3,xmm1
ucomiss xmm0,xmm3
jb hud_right_gap
subss xmm0,xmm1
jmp hud_ready
hud_right_gap:
subss xmm0,[rbx+520]
addss xmm1,[rbx+536]
divss xmm0,xmm1
mulss xmm0,[rbx+536]
addss xmm0,[rbx+520]
hud_ready:
cvttss2si eax,xmm0
jmp store_point
validation_coords:
mov r8d,640
calculate:
mov eax,[rsp+0x20]
imul eax,r8d
cdq
idiv ecx
xor edx,edx
test eax,eax
cmovs eax,edx
dec r8d
cmp eax,r8d
cmovg eax,r8d
store_point:
mov [rbx+256],eax
inc qword ptr [rbx+64]
lea rax,[rbx+256]
jmp restore
fallback:
mov rax,[rsp+0x90]
restore:
movdqu xmm0,[rsp+0x30]
movdqu xmm1,[rsp+0x40]
movdqu xmm2,[rsp+0x50]
movdqu xmm3,[rsp+0x60]
movdqu xmm4,[rsp+0x70]
movdqu xmm5,[rsp+0x80]
add rsp,0xa0
pop r11
pop r10
pop r9
pop r8
pop rdx
pop rcx
pop rbx
ret
main_menu:
jmp qword ptr [r11+120]
resetclip:
mov dword ptr [r11+96],0
done:
ret
"""
# Edge scrolling reads raw coordinates through +88, independently of +A8.
# Re-encode normalized UI coordinates with the original forward transform;
# the caller applies the inverse transform before checking its 640-wide edges.
raw_asm=f"""
mov r11,{base}
mov r10,[rsp+0x30]
sub r10,r11
cmp r10,0x36ea12
jne raw_original
cmp dword ptr [r11+0x106d748],3
jne raw_original
cmp dword ptr [r11+0xe7fa7c],0
jne raw_original
cmp dword ptr [r11+0xdaddc0],640
jb raw_original
push rbx
sub rsp,0x30
mov rbx,rdx
mov rax,{base+0x22ee40}
call rax
mov r11,{data}
mov r10,[r11+48]
mov ecx,[r10+8]
test ecx,ecx
jle raw_return
mov eax,[rbx]
imul eax,eax,640
cdq
idiv ecx
mov [rsp+0x20],eax
mov ecx,[r10+12]
test ecx,ecx
jle raw_return
mov eax,[rbx+4]
imul eax,eax,480
cdq
idiv ecx
mov [rsp+0x24],eax
mov rdx,[rsp+0x20]
mov [r11+160],rdx
inc qword ptr [r11+168]
mov rcx,rbx
mov rax,{base+0x424b60}
call rax
raw_return:
mov rax,rbx
add rsp,0x30
pop rbx
ret
raw_original:
mov rax,{base+0x22ee40}
jmp rax
"""
assert q(mvt+0x88)==base+0x22ee40,'Unexpected raw cursor provider'
raw_code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(raw_asm)[0])
assert len(raw_code)<1024
w(block+2560,raw_code)
code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(asm)[0]);w(block,code);w(data+8,struct.pack('<Q',base+0xE7FA7C));w(data+16,struct.pack('<Q',base+0xDADDC0));w(data+24,struct.pack('<Q',base+0x106D748));w(block+8192,r(mvt-8,520));w(block+8200+0xA8,struct.pack('<Q',block));setter=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm('mov [rcx+0x140],rdx; sub rsp,0x28; mov rax,%d; call rax; add rsp,0x28; ret' % block)[0]);assert q(mvt+0xA0)==base+0x233720;w(block+2048,setter);w(block+8200+0xA0,struct.pack('<Q',block+2048));w(block+8200+0x88,struct.pack('<Q',block+2560));old=ctypes.c_ulong();assert k.VirtualProtectEx(h,block,4096,0x20,ctypes.byref(old));k.FlushInstructionCache(h,block,4096)
w(data+120,struct.pack('<Q',menu_getter))
w(data+32,struct.pack('<Q',base));w(data+40,struct.pack('<Q',base+0x6061B0));w(data+48,struct.pack('<Q',base+0x12DBD20))
user=ctypes.WinDLL('user32')
remote_user=int(subprocess.check_output(['powershell','-NoProfile','-Command',"(Get-Process -Id %d).Modules | Where-Object { $_.ModuleName -eq 'user32.dll' } | ForEach-Object { $_.BaseAddress.ToInt64() }" % process['pid']],text=True,creationflags=0x08000000).strip())
def remote_api(name):return remote_user+ctypes.cast(getattr(user,name),ctypes.c_void_p).value-user._handle
w(data+56,struct.pack('<Q',remote_api('ClipCursor')))
w(data+104,struct.pack('<Q',remote_api('GetForegroundWindow')))
w(data+112,struct.pack('<Q',q(base+0x10B6DB8)))
w(data+512,struct.pack('<8f',640,.5,140.8,160,384,400,19.2,16))
samples=[]
stop=Path('work/widescreen-test/stop-adaptive-mouse')
stop.unlink(missing_ok=True)
try:
 w(mouse,struct.pack('<Q',block+8200));print('Raw-coordinate battlefield mouse correction active180seconds',flush=True)
 for i in range(2147483647):
  time.sleep(1)
  samples.append(dict(seconds=i+1,queries=q(data+64),native=struct.unpack('<ii',r(data+72,8)),adjusted=struct.unpack('<ii',r(data+256,8)),raw=struct.unpack('<ii',r(data+80,8)),scroll=struct.unpack('<ii',r(data+160,8)),scroll_queries=q(data+168),camera=struct.unpack('<ii',r(base+0xED3BC0,8)),menu=struct.unpack('<I',r(base+0xE7FA7C,4))[0]))
  if i%5==0:print(samples[-1],flush=True)
  if stop.exists():break
except AssertionError:
 print("Game memory unavailable",flush=True)
finally:
 try:
  if q(mouse)==block+8200:w(mouse,struct.pack('<Q',mvt))
  Path('work/widescreen-test/adaptive-mouse-log.json').write_text(json.dumps(samples,indent=2))
  print('Original mouse provider restored',flush=True)
 except AssertionError:
  print("Game closed; hooks released with process",flush=True)
