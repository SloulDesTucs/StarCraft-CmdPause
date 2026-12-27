"""Game-thread survivor recall using the native selection setter."""
def build_survivor_recall(base,cd,forward):
 return f'''
push rbx
push rsi
push rdi
push r12
push r13
sub rsp,0x30
mov rbx,{cd}
mov rax,{forward}
call rax
mov [rsp+0x20],rax
cmp dword ptr [rbx+0xe000],1
jne finish
mov dword ptr [rbx+0xe000],2
mov rax,{base+0x106d748}
cmp dword ptr [rax],3
jne cancel
mov rax,{base+0x106fe28}
cmp byte ptr [rax],0
jne cancel
mov rax,{base+0xe7fa7c}
cmp dword ptr [rax],0
jne cancel
cmp dword ptr [rbx+0xe004],48
ja cancel
xor r12d,r12d
xor r13d,r13d
check:
cmp r12d,[rbx+0xe004]
jae select_survivors
mov eax,r12d
imul eax,24
lea rsi,[rbx+rax+0xe100]
mov rcx,[rsi]
test rcx,rcx
jz next
movzx eax,byte ptr [rcx+0xe9]
cmp eax,[rsi+12]
jne next
movzx eax,byte ptr [rcx+0x68]
cmp eax,[rsi+16]
jne next
cmp dword ptr [rcx+0x10],0
jle next
cmp qword ptr [rcx+0x18],0
je next
cmp byte ptr [rcx+0x69],0
je next
mov rax,{base+0x1c6410}
call rax
cmp eax,[rsi+8]
jne next
mov [rbx+r13*4+0x4040],eax
mov rcx,[rsi]
mov [rbx+r13*8+0x7040],rcx
cmp r13d,12
jae counted
mov [rbx+r13*8+0xe800],rcx
counted:
inc r13d
next:
inc r12d
jmp check
select_survivors:
inc qword ptr [rbx]
mov [rbx+12],r13d
mov ecx,r13d
cmp ecx,12
jbe native_count
mov ecx,12
native_count:
lea rdx,[rbx+0xe800]
mov r8d,1
mov r9d,1
mov rax,{base+0x3d8e20}
call rax
mov rsi,{base+0x10a1e20}
lea rdi,[rbx+0xc000]
mov ecx,12
rep movsq
inc qword ptr [rbx]
mov [rbx+0xe008],r13d
inc dword ptr [rbx+0xe00c]
cancel:
mov dword ptr [rbx+0xe000],0
finish:
mov rax,[rsp+0x20]
add rsp,0x30
pop r13
pop r12
pop rdi
pop rsi
pop rbx
ret
'''
