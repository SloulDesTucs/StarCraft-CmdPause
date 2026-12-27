"""Temporary callback observer. Captures native drag candidates; does not extend selection."""
from pathlib import Path
import ctypes,struct,subprocess,json,sys,time,traceback
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'analysis-deps'))
from keystone import Ks,KS_ARCH_X86,KS_MODE_64

def build(base,data):
 return f'''
push rbx
push rsi
push rdi
push r12
push r13
sub rsp,0x30
mov rbx,{data}
mov rax,{base+0x4172b0}
call rax
mov [rsp+0x20],rax
mov rax,{base+0x106d748}
cmp dword ptr [rax],3
jne done
mov rax,{base+0xe7fa7c}
cmp dword ptr [rax],0
jne done
mov rcx,{base+0x10b0d20}
mov rax,[rcx]
mov [rbx+24],rax
mov rax,{base+0x1b9e90}
call rax
test rax,rax
jz done
mov r12,rax
mov rsi,rax
xor edi,edi
xor r13d,r13d
mov dword ptr [rbx+8],0
candidate:
cmp edi,2048
jae release
mov rcx,[rsi+rdi*8]
test rcx,rcx
jz release
mov [rbx+64+rdi*8],rcx
mov rax,{base+0xdd5b5c}
mov al,[rax]
cmp byte ptr [rcx+0x68],al
jne next
mov [rsp+0x28],rcx
mov rax,{base+0x1c7690}
call rax
test eax,eax
jz next
mov rcx,[rsp+0x28]
mov rax,{base+0x10908e0}
movzx edx,byte ptr [rax]
mov rax,{base+0x1c7ca0}
call rax
test eax,eax
jz next
mov rcx,[rsp+0x28]
mov rax,{base+0x1c6280}
call rax
movzx ecx,ax
mov rax,{base+0x417c80}
call rax
test eax,eax
jnz next
mov rcx,[rsp+0x28]
mov rax,{base+0x1c6410}
call rax
test eax,eax
jz next
mov [rbx+0x4040+r13*4],eax
inc r13d
next:
inc edi
jmp candidate
release:
mov [rbx+8],edi
mov [rbx+12],r13d
mov rcx,r12
mov rax,{base+0x1b9ba0}
call rax
inc qword ptr [rbx]
done:
mov rax,[rsp+0x20]
add rsp,0x30
pop r13
pop r12
pop rdi
pop rsi
pop rbx
ret
'''

