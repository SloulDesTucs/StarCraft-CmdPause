import ctypes,struct,time,json,sys,subprocess
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from keystone import *
k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=ctypes.c_void_p;k.VirtualAllocEx.restype=ctypes.c_void_p;k.VirtualAllocEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_ulong]
for f in ['ReadProcessMemory','WriteProcessMemory']:getattr(k,f).argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
k.VirtualProtectEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_void_p];k.FlushInstructionCache.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t]
processes=json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',"@(Get-Process StarCraft -ErrorAction SilentlyContinue | ForEach-Object { @{ pid=$_.Id; base=$_.MainModule.BaseAddress.ToInt64(); version=$_.MainModule.FileVersionInfo.FileVersion } }) | ConvertTo-Json -Compress"],text=True,creationflags=0x08000000) or '[]')
if isinstance(processes,dict):processes=[processes]
assert len(processes)==1,'Exactly one StarCraft process required'
process=processes[0];assert process['version']=='1.23.10.13515'
h=k.OpenProcess(0x438,False,process['pid']);assert h
def r(a,n):
 b=ctypes.create_string_buffer(n);assert k.ReadProcessMemory(h,a,b,n,None);return b.raw
def w(a,b):assert k.WriteProcessMemory(h,a,b,len(b),None)
def q(a):return struct.unpack('<Q',r(a,8))[0]
base=process['base'];obj=q(base+0x12cbaf0);vt=q(obj);assert vt==base+0xb72068
block=k.VirtualAllocEx(h,None,2097152,0x3000,4);assert block;data=block+4096
asm=f"""push rbx
push rsi
push rdi
push rcx
push rdx
push r8
push r9
mov rbx,{data}
mov r11,[rbx+24]
cmp dword ptr [r11+8],0
jle bypass
cmp dword ptr [r11+12],0
jle bypass
mov dword ptr [r11],0
cvtsi2ss xmm0,dword ptr [r11+12]
cvtsi2ss xmm1,dword ptr [r11+8]
divss xmm0,xmm1
mov eax,0x3faaaaab
movd xmm1,eax
mulss xmm0,xmm1
movss [rbx+40],xmm0
mov eax,0x3f800000
movd xmm1,eax
subss xmm1,xmm0
movss [rbx+48],xmm1
mov eax,0x3f000000
movd xmm2,eax
mulss xmm1,xmm2
movss [rbx+44],xmm1
mov rsi,[rbx+8]
mov rcx,[rsi+8]
cmp rcx,1000000
ja bypass
mov [rbx+136],rcx
mov rsi,[rsi+16]
mov [rbx+128],rsi
lea rdi,[rbx+12288]
rep movsb
mov rsi,[rbx+8]
lea rax,[rbx+12288]
mov [rsi+16],rax
mov qword ptr [rbx+144],0
mov r8,[rdx+0x1d0010]
cmp r8,512
ja done
mov r10,[rdx+0x1d0008]
test r8,r8
jz done
mov dword ptr [rbx+608],0
mov dword ptr [rbx+600],0
mov dword ptr [rbx+184],0
mov dword ptr [rbx+616],0
mov rax,[rbx+32]
cmp dword ptr [rax],4
jne splash_checked
cmp r8,6
je splash_six
cmp r8,7
jne splash_checked
mov rax,[r10+8]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],0
jne splash_checked
mov rax,[r10+24]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],6
jne splash_checked
mov rax,[r10+40]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],6
jne splash_checked
mov rax,[r10+56]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],6
jne splash_checked
mov rax,[r10+72]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],0
jne splash_checked
mov rax,[r10+88]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],3
jne splash_checked
mov rax,[r10+104]
cmp dword ptr [rax],0
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],0
jne splash_checked
mov rax,[r10+72]
jmp splash_logo
splash_six:
mov rax,[r10+8]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],0
jne splash_checked
mov rax,[r10+24]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],6
jne splash_checked
mov rax,[r10+40]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],6
jne splash_checked
mov rax,[r10+56]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],0
jne splash_checked
mov rax,[r10+72]
cmp dword ptr [rax],1
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],3
jne splash_checked
mov rax,[r10+88]
cmp dword ptr [rax],0
jne splash_checked
cmp dword ptr [rax+4],0
jne splash_checked
cmp dword ptr [rax+0x44],0
jne splash_checked
mov rax,[r10+56]
jmp splash_logo
splash_logo:
cmp dword ptr [rax+0x5c],4
jne splash_checked
mov edx,[rax+0x48]
mov rax,[rbx+8]
mov rax,[rax+16]
add rax,rdx
cmp dword ptr [rax],0x3bcccccd
jne splash_checked
cmp dword ptr [rax+32],0x3d5ccccd
jne splash_checked
mov dword ptr [rbx+616],1
splash_checked:
command:
mov rax,[r10+8]
cmp dword ptr [rax],2
jne check_ui_target
mov dword ptr [rbx+184],1
check_ui_target:
cmp dword ptr [rax],1
jne nextcmd
cmp dword ptr [rax+4],0
jne nextcmd
mov ecx,[rax+0x44]
cmp ecx,31
ja nextcmd
cmp ecx,27
je nextcmd
cmp ecx,3
je nextcmd
lea rsi,[rbx+256]
mov edi,[rsi+rcx*4]
test edi,edi
jz nextcmd
mov rsi,[rbx+8]
mov r9,[rsi+8]
mov rsi,[rsi+16]
mov ecx,[rax+0x5c]
test ecx,ecx
jz nextcmd
cmp ecx,16384
ja nextcmd
mov [rbx+176],rax
mov edx,[rax+0x48]
imul eax,ecx,1
imul eax,edi
add rax,rdx
cmp rax,r9
ja nextcmd
add rsi,rdx
mov r11,[rbx+32]
cmp dword ptr [r11],3
je gameplay_ui
cmp ecx,4
jne normal_ui
cmp edi,16
jne normal_ui
cmp dword ptr [rsi],0
jne normal_ui
cmp dword ptr [rsi+4],0
jne normal_ui
cmp dword ptr [rsi+16],0
jne normal_ui
cmp dword ptr [rsi+20],0x3f800000
jne normal_ui
cmp dword ptr [rsi+32],0x3f800000
jne normal_ui
cmp dword ptr [rsi+36],0
jne normal_ui
cmp dword ptr [rsi+48],0x3f800000
jne normal_ui
cmp dword ptr [rsi+52],0x3f800000
jne normal_ui
cmp dword ptr [r11],4
jne background_vertex
cmp dword ptr [rbx+616],1
jne menu_background
background_vertex:
movss xmm1,[rsi]
mulss xmm1,[rbx+40]
addss xmm1,[rbx+44]
movss [rsi],xmm1
add rsi,rdi
dec ecx
jnz background_vertex
jmp nextcmd
menu_background:
mov eax,0x3f800000
movd xmm0,eax
divss xmm0,[rbx+40]
movaps xmm2,xmm0
mov eax,0x3f800000
movd xmm1,eax
subss xmm2,xmm1
mov eax,0x3f000000
movd xmm1,eax
mulss xmm2,xmm1
menu_background_vertex:
movss xmm1,[rsi+4]
mulss xmm1,xmm0
subss xmm1,xmm2
movss [rsi+4],xmm1
add rsi,rdi
dec ecx
jnz menu_background_vertex
jmp nextcmd
gameplay_ui:
cmp dword ptr [rbx+184],0
jne normal_ui
mov r11,[rbx+176]
cmp dword ptr [r11+0x48],0
jne nextcmd
cmp ecx,4
jne normal_ui
cmp edi,16
jne normal_ui
cmp dword ptr [rsi],0
jne normal_ui
cmp dword ptr [rsi+32],0x3f800000
jne normal_ui
cmp dword ptr [rsi+4],0
jne normal_ui
mov eax,[rsi+20]
cmp eax,0x3ec00000
jb normal_ui
cmp eax,0x3ed00000
ja normal_ui
mov rax,[rbx+176]
mov [rbx+144],rax
mov edx,[rax+0x48]
mov [rbx+152],edx
mov edx,[rax+0x5c]
mov [rbx+156],edx
mov rdx,[rbx+136]
lea rdi,[rbx+12288]
add rdi,rdx
xor edx,edx
mov dword ptr [rbx+200],0
hud_region:
mov ecx,[rbx+200]
movss xmm1,[rbx+512+rcx*4]
cmp ecx,2
jne background_start_ready
mov eax,0x3c4ccccd
movd xmm3,eax
addss xmm1,xmm3
background_start_ready:
movss [rbx+216],xmm1
movaps xmm0,xmm1
call map_x
movss [rbx+208],xmm0
movss xmm1,[rbx+516+rcx*4]
cmp ecx,1
jne background_end_ready
mov eax,0x3c4ccccd
movd xmm3,eax
addss xmm1,xmm3
background_end_ready:
movss [rbx+592],xmm1
movaps xmm0,xmm1
call map_x
movss [rbx+212],xmm0
subss xmm1,[rbx+216]
mulss xmm1,[rbx+40]
movss [rbx+220],xmm1
cmp dword ptr [rbx+200],1
jne hud_tile
movss xmm0,[rbx+208]
movss xmm1,[rbx+216]
call emit_hud_pair
movss xmm0,[rbx+208]
addss xmm0,[rbx+220]
movss [rbx+224],xmm0
movss xmm1,[rbx+592]
call emit_hud_pair
movss xmm0,[rbx+224]
ucomiss xmm0,[rbx+212]
jae hud_region_done
movss xmm1,[rbx+592]
call emit_hud_pair
movss xmm0,[rbx+212]
movss xmm1,[rbx+592]
call emit_hud_pair
jmp hud_region_done
hud_tile:
cmp edx,1000
jae hud_tile_fallback
movss xmm0,[rbx+208]
movss xmm1,[rbx+216]
call emit_hud_pair
movss xmm2,[rbx+208]
addss xmm2,[rbx+220]
minss xmm2,[rbx+212]
cmp dword ptr [rbx+200],3
je tile_endpoint
movss xmm2,[rbx+212]
tile_endpoint:
movss [rbx+224],xmm2
movaps xmm1,xmm2
subss xmm1,[rbx+208]
divss xmm1,[rbx+40]
addss xmm1,[rbx+216]
movaps xmm0,xmm2
call emit_hud_pair
movss xmm0,[rbx+224]
movss [rbx+208],xmm0
ucomiss xmm0,[rbx+212]
jae hud_region_done
cmp dword ptr [rbx+200],3
jne hud_tile
movss xmm1,[rbx+528]
movss xmm2,[rbx+212]
call emit_metal_panels
hud_region_done:
inc dword ptr [rbx+200]
cmp dword ptr [rbx+200],5
jb hud_region
mov rax,[rbx+176]
mov r9,[rbx+136]
mov [rax+0x48],r9d
lea ecx,[rdx+rdx]
mov [rax+0x5c],ecx
shl rdx,5
add rdx,r9
mov rax,[rbx+8]
mov [rax+8],rdx
jmp nextcmd
hud_tile_fallback:
mov ecx,4
mov edi,16
jmp normal_ui
emit_metal_panels:
movss [rbx+560],xmm0
movss [rbx+564],xmm2
movss [rbx+568],xmm1
metal_panel:
mov eax,0x3d4ccccd
movd xmm3,eax
mulss xmm3,[rbx+40]
addss xmm3,[rbx+560]
minss xmm3,[rbx+564]
movss [rbx+572],xmm3
subss xmm3,[rbx+560]
mov eax,0x3f000000
movd xmm2,eax
mulss xmm3,xmm2
mov eax,0x3b4ccccd
movd xmm2,eax
mulss xmm2,[rbx+40]
minss xmm2,xmm3
movss [rbx+576],xmm2
divss xmm2,[rbx+40]
cmp dword ptr [rbx+200],1
jne metal_positive
xorps xmm3,xmm3
subss xmm3,xmm2
movaps xmm2,xmm3
metal_positive:
addss xmm2,[rbx+568]
movss [rbx+580],xmm2
movss xmm0,[rbx+560]
movss xmm1,[rbx+568]
call emit_hud_pair
movss xmm0,[rbx+560]
addss xmm0,[rbx+576]
movss xmm1,[rbx+580]
call emit_hud_pair
movss xmm0,[rbx+560]
addss xmm0,[rbx+576]
movss xmm1,[rbx+580]
call emit_hud_pair
movss xmm0,[rbx+572]
subss xmm0,[rbx+576]
movss xmm1,[rbx+580]
call emit_hud_pair
movss xmm0,[rbx+572]
subss xmm0,[rbx+576]
movss xmm1,[rbx+580]
call emit_hud_pair
movss xmm0,[rbx+572]
movss xmm1,[rbx+568]
call emit_hud_pair
movss xmm0,[rbx+572]
movss [rbx+560],xmm0
ucomiss xmm0,[rbx+564]
jb metal_panel
ret
emit_hud_pair:
movss [rdi],xmm0
movss [rdi+16],xmm0
mov eax,[rsi+4]
mov [rdi+4],eax
mov eax,[rsi+20]
mov [rdi+20],eax
movss xmm0,[rsi+40]
subss xmm0,[rsi+8]
mulss xmm0,xmm1
addss xmm0,[rsi+8]
movss [rdi+8],xmm0
movss [rdi+24],xmm0
mov eax,[rsi+12]
mov [rdi+12],eax
mov eax,[rsi+28]
mov [rdi+28],eax
add rdi,32
inc edx
ret
normal_ui:
mov r11,[rbx+32]
cmp dword ptr [r11],3
jne tooltip_done
movzx eax,word ptr [r10]
and eax,0x3fff
cmp eax,0x1b
jne tooltip_done
mov r11,[rbx+176]
cmp dword ptr [r11+0x44],2
jne tooltip_active_check
cmp ecx,4
jne tooltip_active_check
cmp edi,8
jne tooltip_active_check
mov dword ptr [rbx+600],1
mov dword ptr [rbx+604],0
cmp dword ptr [rsi],0x3f000000
jb tooltip_active_check
mov eax,[rbx+48]
mov [rbx+604],eax
tooltip_active_check:
cmp dword ptr [rbx+600],0
je tooltip_done
movss xmm0,[rbx+40]
movss xmm2,[rbx+604]
tooltip_vertex:
movss xmm1,[rsi]
mulss xmm1,xmm0
addss xmm1,xmm2
movss [rsi],xmm1
add rsi,rdi
dec ecx
jnz tooltip_vertex
jmp nextcmd
tooltip_done:
mov r11,[rbx+32]
cmp dword ptr [r11],3
jne marker_check_done
movzx eax,word ptr [r10]
and eax,0x3fff
cmp eax,0x10
je nextcmd
marker_check_done:
mov r11,[rbx+176]
cmp dword ptr [r11+0x44],2
jne regular_ui
cmp ecx,10
jne regular_ui
cmp edi,8
jne regular_ui
movzx eax,word ptr [r10]
and eax,0x3fff
cmp eax,0x12
jne regular_ui
mov r11,[rbx+32]
cmp dword ptr [r11],3
jne regular_ui
movss xmm0,[rbx+40]
selection_vertex:
movss xmm1,[rsi]
mulss xmm1,xmm0
movss [rsi],xmm1
add rsi,rdi
dec ecx
jnz selection_vertex
jmp nextcmd
regular_ui:
mov dword ptr [rbx+588],0
mov r11,rsi
mov eax,ecx
classify_ui_vertices:
cmp dword ptr [r11+4],0x3eaaaaab
ja command_centered
add r11,rdi
dec eax
jnz classify_ui_vertices
jmp command_classified
command_centered:
mov dword ptr [rbx+588],1
command_classified:
mov r11,[rbx+32]
cmp dword ptr [r11],3
jne clip_done
movzx eax,word ptr [r10]
and eax,0x3fff
cmp eax,0x16
jne clip_done
mov r11,[rbx+176]
cmp dword ptr [r11+0x44],0
jne clip_done
mov rax,[r11+0x70]
test rax,rax
jz clip_done
cmp dword ptr [rax],1
jne clip_done
cmp dword ptr [rax+20],0x3eaaaaab
ja clip_done
cmp dword ptr [rax+16],0x3e800000
jb clip_done
mov edx,[rbx+608]
cmp edx,512
jae clip_done
imul edx,48
lea rdx,[rbx+rdx+1200000]
mov [rdx],r11
mov [rdx+8],rax
movdqu xmm4,[rax]
movdqu [rdx+16],xmm4
movdqu xmm4,[rax+16]
movdqu [rdx+32],xmm4
movss xmm0,[rax+16]
mulss xmm0,[rbx+40]
movss xmm3,[rbx+48]
cmp dword ptr [rbx+588],0
je clip_anchor_ready
movss xmm3,[rbx+44]
clip_anchor_ready:
addss xmm0,xmm3
movss [rdx+32],xmm0
movss xmm0,[rax+24]
mulss xmm0,[rbx+40]
movss [rdx+40],xmm0
lea rax,[rdx+16]
mov [r11+0x70],rax
inc dword ptr [rbx+608]
clip_done:
movss xmm0,[rbx+40]
movss xmm2,[rbx+44]
vertex:
movss xmm1,[rsi]
mov r11,[rbx+32]
cmp dword ptr [r11],3
jne centered
cmp dword ptr [rbx+588],0
jne centered
movaps xmm0,xmm1
call map_x
movss [rsi],xmm0
movss xmm0,[rbx+40]
jmp vertex_done
centered:
mulss xmm1,xmm0
addss xmm1,xmm2
movss [rsi],xmm1
vertex_done:
add rsi,rdi
inc qword ptr [rbx+64]
dec ecx
jnz vertex
nextcmd:
add r10,16
dec r8
jnz command
done:
mov rcx,[rsp+24]
mov rdx,[rsp+16]
mov r8,[rsp+8]
mov r9,[rsp]
sub rsp,32
call qword ptr [rbx]
add rsp,32
mov ecx,[rbx+608]
lea rdx,[rbx+1200000]
restore_clip:
test ecx,ecx
jz restored_clips
mov rax,[rdx]
mov r11,[rdx+8]
mov [rax+0x70],r11
add rdx,48
dec ecx
jmp restore_clip
restored_clips:
mov rsi,[rbx+8]
mov rdx,[rbx+128]
mov [rsi+16],rdx
mov rdx,[rbx+136]
mov [rsi+8],rdx
mov rdx,[rbx+144]
test rdx,rdx
jz returned
mov ecx,[rbx+152]
mov [rdx+0x48],ecx
mov ecx,[rbx+156]
mov [rdx+0x5c],ecx
returned:
pop r9
pop r8
pop rdx
pop rcx
pop rdi
pop rsi
pop rbx
ret
bypass:
mov r11,[rbx]
pop r9
pop r8
pop rdx
pop rcx
pop rdi
pop rsi
pop rbx
jmp r11
map_x:
mulss xmm0,[rbx+40]
ucomiss xmm1,[rbx+516]
jbe mapped
ucomiss xmm1,[rbx+520]
jb connector_right
addss xmm0,[rbx+48]
ret
connector_right:
movaps xmm3,xmm1
subss xmm3,[rbx+516]
divss xmm3,[rbx+544]
mulss xmm3,[rbx+48]
addss xmm0,xmm3
mapped:
ret
"""
code=bytes(Ks(KS_ARCH_X86,KS_MODE_64).asm(asm)[0]);w(block,code);w(data,struct.pack('<Q',q(vt+56)));w(data+8,struct.pack('<Q',base+0xDEF8D0))
w(data+16,struct.pack('<Q',base+0xDADDC0))
original_margin=r(base+0x12DBD20,4)
w(data+24,struct.pack('<Q',base+0x12DBD20));w(data+32,struct.pack('<Q',base+0x106D748))
w(data+512,struct.pack('<6f',0,.22,.25,.6,.625,1))
w(data+544,struct.pack('<2f',.03,.025))
strides=[]
for i in range(32):
 flags=struct.unpack('<I',r(base+0x12DC520+i*0x88+24,4))[0]
 stride=sum(size for bit,size in [(1,8),(2,8),(4,8),(8,8),(16,4),(32,8)] if flags&bit);strides.append(stride)
w(data+256,struct.pack('<32I',*strides));print('Shader strides',strides)
w(block+8192,r(vt-8,520));w(block+8200+56,struct.pack('<Q',block));old=ctypes.c_ulong();assert k.VirtualProtectEx(h,block,4096,0x20,ctypes.byref(old));k.FlushInstructionCache(h,block,len(code))
stop=Path('work/widescreen-test/stop-adaptive-renderer');stop.unlink(missing_ok=True)
try:
 w(obj,struct.pack('<Q',block+8200));print('Adaptive HUD trial active180seconds',flush=True)
 for i in range(2147483647):
  time.sleep(1)
  if stop.exists():break
  if i%5==0:print('seconds',i,'HUD vertices',q(data+64),flush=True)
except AssertionError:
 print("Game memory unavailable",flush=True)
finally:
 try:
  if q(obj)==block+8200:w(obj,struct.pack('<Q',vt))
  w(base+0x12DBD20,original_margin)
  print('Original renderer restored',flush=True)
 except AssertionError:
  print("Game closed; hooks released with process",flush=True)
