"""Game-thread train callback. No simulation update and no queued train duplicate."""
def build(base, data, cancel=False):
 before_cancel = """
xor edx,edx
xor ecx,ecx
count_before_cancel:
cmp word ptr [r12+0xdc+rcx*2],0xe4
je next_before_cancel
inc edx
next_before_cancel:
inc ecx
cmp ecx,5
jb count_before_cancel
mov [rsp+0x44],edx
mov dword ptr [rsp+0x48],0
cmp word ptr [rsp+0x20],0
je cancelling_active
cmp word ptr [rsp+0x20],0xfe
jne cancel_kind_done
cmp edx,1
jne cancel_kind_done
cancelling_active:
mov dword ptr [rsp+0x48],1
cancel_kind_done:
""" if cancel else ""
 after_cancel = """
cmp dword ptr [rsp+0x48],1
jne cancel_cleanup_done
xor edx,edx
xor ecx,ecx
count_after_cancel:
cmp word ptr [r12+0xdc+rcx*2],0xe4
je next_after_cancel
inc edx
next_after_cancel:
inc ecx
cmp ecx,5
jb count_after_cancel
cmp edx,[rsp+0x44]
jae cancel_cleanup_done
mov qword ptr [r12+0x158],0
mov byte ptr [r12+0x146],0
cancel_cleanup_done:
""" if cancel else ""
 return f"""
push rbx
push rsi
push rdi
push r12
push r13
push r14
push r15
sub rsp,0xb0
mov rbx,{data}
mov [rsp+0x20],rcx
mov [rsp+0x28],rdx
mov [rsp+0x30],r8
mov [rsp+0x38],r9
mov rax,{base+0x106d748}
cmp dword ptr [rax],3
jne passthrough
mov rax,{base+0x1067d0c}
cmp byte ptr [rax],1
jne passthrough
mov rax,{base+0x106fe28}
cmp byte ptr [rax],0
jne passthrough
cmp cx,{255 if cancel else 105}
ja passthrough
mov rax,{base+0x10a1e20}
mov r12,[rax]
test r12,r12
jz passthrough
cmp qword ptr [rax+8],0
jne passthrough
movzx r13d,byte ptr [r12+0x68]
cmp r13d,8
jae passthrough
cmp dword ptr [rbx+8],0
jne passthrough
mov dword ptr [rbx+8],1
mov rax,{base+0xdd5b50}
mov r14,[rax]
mov [rax],r13d
mov [rax+4],r13d
mov rax,{base+0x10a1e80}
movzx r15d,byte ptr [rax]
imul r13,r13,96
mov rax,{base+0x10a1b20}
add r13,rax
mov rsi,r13
lea rdi,[rsp+0x50]
mov ecx,12
rep movsq
mov rsi,{base+0x10a1e20}
mov rdi,r13
mov ecx,12
rep movsq
mov byte ptr [rsp+0x40],{0x20 if cancel else 0x1f}
mov ax,[rsp+0x20]
mov [rsp+0x41],ax
mov [rbx+24],r12
mov [rbx+32],ax
mov rax,[r12+0xdc]
mov [rbx+40],rax
mov ax,[r12+0xe4]
mov [rbx+48],ax
{before_cancel}
lea rcx,[rsp+0x40]
mov rax,{base+(0x379c20 if cancel else 0x376bd0)}
call rax
{after_cancel}
mov rax,[r12+0xdc]
mov [rbx+56],rax
mov ax,[r12+0xe4]
mov [rbx+64],ax
lea rsi,[rsp+0x50]
mov rdi,r13
mov ecx,12
rep movsq
mov rax,{base+0xdd5b50}
mov [rax],r14
mov rax,{base+0x10a1e80}
mov [rax],r15b
inc qword ptr [rbx]
mov dword ptr [rbx+8],0
xor eax,eax
jmp finish
passthrough:
mov rcx,[rsp+0x20]
mov rdx,[rsp+0x28]
mov r8,[rsp+0x30]
mov r9,[rsp+0x38]
call qword ptr [rbx+16]
finish:
add rsp,0xb0
pop r15
pop r14
pop r13
pop r12
pop rdi
pop rsi
pop rbx
ret
"""
