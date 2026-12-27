"""Generalized queue-delta forwarding for the four live-observed packet formats.
Requires a proven one-argument game-thread callback; does not install hooks.
"""
from automatic_callbacks import build_order as base_build

def build_order(base,data):
 s=base_build(base,data)
 s=s.replace('cmp eax,12\njne finish', 'mov [rbx+80],eax\ncmp eax,2\nje length_ok\ncmp eax,12\nje length_ok\ncmp eax,13\njne finish\nlength_ok:')
 s=s.replace('cmp byte ptr [rsi],0x60\njne finish', '''cmp dword ptr [rbx+80],12
jne check_target
cmp byte ptr [rsi],0x60
jne finish
mov r13d,0
jmp choose_template
check_target:
cmp dword ptr [rbx+80],13
jne check_short
cmp byte ptr [rsi],0x61
jne finish
mov r13d,1
jmp choose_template
check_short:
cmp byte ptr [rsi],0x1a
je short_ok
cmp byte ptr [rsi],0x2b
jne finish
short_ok:
mov r13d,2
choose_template:
mov eax,r13d
inc eax
shl eax,12
mov [rbx+88],eax
shl r13d,5
lea rdx,[rbx+128+r13]
mov eax,[rdx]
mov [rbx+40],eax
xor ecx,ecx
copy_offsets:
cmp ecx,[rbx+44]
jae offsets_done
mov eax,[rdx+4+rcx*4]
mov [rbx+256+rcx*4],eax
inc ecx
jmp copy_offsets
offsets_done:''')
 s=s.replace('lea rdi,[rbx+4096+rax]', 'add eax,[rbx+88]\nlea rdi,[rbx+rax]')
 s=s.replace('mov rax,[rsi]\nmov [rdi],rax\nmov eax,[rsi+8]\nmov [rdi+8],eax','mov rdx,rsi\nmov ecx,[rbx+80]\nrep movsb\nmov rsi,rdx')
 s=s.replace('lea rcx,[rbx+4096]','mov ecx,[rbx+88]\nadd rcx,rbx')
 return s

def templates(extras,selected):
 from extended_orders import select_packet
 result=[]
 for size in (12,13,2):
  payload=bytearray();offsets=[]
  for i in range(0,len(extras),12):
   payload+=select_packet(extras[i:i+12]);offsets.append(len(payload));payload+=bytes(size)
  payload+=select_packet(selected)
  result.append((bytes(payload),offsets))
 return result
