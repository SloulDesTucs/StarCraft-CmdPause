"""Temporary callback observer. Captures native drag candidates; does not extend selection."""
from pathlib import Path
import ctypes,struct,subprocess,json,sys,time,traceback
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'analysis-deps'))
from keystone import Ks,KS_ARCH_X86,KS_MODE_64

def build(base,data):
 return f"""
push rbx
push rsi
push rdi
push r12
push r13
sub rsp,0x30
mov rbx,{data}
mov rax,{base+0x1092294}
mov eax,[rax]
mov [rbx+32],eax
call qword ptr [rbx+16]
mov [rsp+0x20],rax
cmp dword ptr [rbx+4],0
jne finish
mov rax,{base+0xe7fa7c}
cmp dword ptr [rax],0
jne finish
mov rax,{base+0x1067d0c}
cmp byte ptr [rax],1
jne finish
mov rsi,{base+0x10a1e20}
lea rdi,[rbx+512]
mov ecx,12
verify_selection:
mov rax,[rsi]
cmp rax,[rdi]
jne finish
add rsi,8
add rdi,8
dec ecx
jnz verify_selection
mov r12,{base+0x1092294}
mov eax,[r12]
mov [rbx+36],eax
sub eax,[rbx+32]
cmp eax,12
jne finish
mov rsi,{base+0x10922a0}
mov eax,[rbx+32]
add rsi,rax
cmp byte ptr [rsi],0x60
jne finish
mov eax,[r12]
add eax,[rbx+40]
mov rdx,{base+0x1090874}
cmp eax,[rdx]
ja finish
xor r13d,r13d
copy_orders:
cmp r13d,[rbx+44]
jae enqueue
mov eax,[rbx+256+r13*4]
lea rdi,[rbx+4096+rax]
mov rax,[rsi]
mov [rdi],rax
mov eax,[rsi+8]
mov [rdi+8],eax
inc r13d
jmp copy_orders
enqueue:
lea rcx,[rbx+4096]
mov edx,[rbx+40]
mov rax,{base+0x3921a0}
call rax
mov eax,[r12]
sub eax,[rbx+36]
mov [rbx+48],eax
cmp eax,[rbx+40]
jne failed
mov dword ptr [rbx+4],1
jmp finish
failed:
mov dword ptr [rbx+4],2
finish:
inc dword ptr [rbx]
mov rax,[rsp+0x20]
add rsp,0x30
pop r13
pop r12
pop rdi
pop rsi
pop rbx
ret
"""

