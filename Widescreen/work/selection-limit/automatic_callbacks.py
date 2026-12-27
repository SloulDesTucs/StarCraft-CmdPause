"""Experimental automatic drag groups + repeated native right-click orders. Not release."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis-deps'))
from eligible_callback_observer import build as capture_build
from one_shot_forwarding import build as order_build

def build_capture(base,data):
 s=capture_build(base,data)
 s=s.replace(f'mov rax,{base+0x4172b0}', 'inc qword ptr [rbx]\n'+f'mov rax,{base+0x4172b0}',1)
 s=s.replace('mov [rbx+0x4040+r13*4],eax','mov [rbx+0x4040+r13*4],eax\nmov rcx,[rsp+0x28]\nmov [rbx+0x7040+r13*8],rcx')
 s=s.replace('inc qword ptr [rbx]\ndone:',f'mov rsi,{base+0x10a1e20}\nlea rdi,[rbx+0xc000]\nmov ecx,12\nrep movsq\ndone:\ninc qword ptr [rbx]')
 return s

def build_order(base,data):
 s=order_build(base,data)
 s=s.replace('cmp dword ptr [rbx+4],0\njne finish', '''cmp dword ptr [rbx+52],0
jne finish
mov rax,[rbx+64]
mov rax,[rax]
cmp rax,[rbx+56]
jne invalidate''')
 s=s.replace(f'mov rax,{base+0x1067d0c}\ncmp byte ptr [rax],1\njne finish',f'''mov rax,{base+0x106d748}
cmp dword ptr [rax],3
jne invalidate
xor r13d,r13d
validate_units:
cmp r13d,[rbx+72]
jae units_valid
mov eax,r13d
shl eax,4
lea rdi,[rbx+1024+rax]
mov rcx,[rdi]
movzx eax,byte ptr [rcx+0xe9]
cmp eax,[rdi+8]
jne invalidate
movzx eax,byte ptr [rcx+0x68]
cmp eax,[rdi+12]
jne invalidate
inc r13d
jmp validate_units
units_valid:''')
 s=s.replace('cmp rax,[rdi]\njne finish','cmp rax,[rdi]\njne invalidate')
 s=s.replace('mov dword ptr [rbx+4],1','inc dword ptr [rbx+4]')
 s=s.replace('mov dword ptr [rbx+4],2','invalidate:\nmov dword ptr [rbx+52],1')
 return s
