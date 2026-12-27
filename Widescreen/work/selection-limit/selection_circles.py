"""Game-thread circle reconciliation. Extras use native valid index zero, not HUD slots 12+."""
def build(base,data):
 return f'''
push rbx
push rsi
push rdi
push r12
push r13
sub rsp,0x30
mov rbx,{data}
call qword ptr [rbx+40]
mov [rsp+0x20],rax
inc qword ptr [rbx]
mov rax,{base+0x106d748}
cmp dword ptr [rax],3
jne abandon
mov r12,[rbx+16]
test r12,r12
jz cleanup
cmp dword ptr [r12+52],0
jne invalidate
mov rax,[r12+64]
mov rax,[rax]
cmp rax,[r12+56]
jne invalidate
mov rsi,{base+0x10a1e20}
lea rdi,[r12+512]
mov ecx,12
repe cmpsq
jne invalidate
cmp r12,[rbx+8]
je finish
jmp cleanup
invalidate:
xor r12d,r12d
cleanup:
xor r13d,r13d
clear_loop:
cmp r13d,[rbx+24]
jae cleared
mov eax,r13d
shl eax,4
lea rdi,[rbx+256+rax]
mov rsi,[rdi]
movzx eax,byte ptr [rsi+0xe9]
cmp eax,[rdi+8]
jne clear_next
mov rax,{base+0x10a1e20}
xor ecx,ecx
check_native:
cmp rsi,[rax+rcx*8]
je clear_next
inc ecx
cmp ecx,12
jb check_native
cmp qword ptr [rsi+0x18],0
je clear_next
mov rcx,rsi
mov rax,{base+0x1ba4b0}
call rax
clear_next:
inc r13d
jmp clear_loop
cleared:
mov dword ptr [rbx+24],0
mov [rbx+8],r12
test r12,r12
jz finish
xor r13d,r13d
mark_loop:
cmp r13d,[r12+72]
jae finish
mov eax,r13d
shl eax,4
lea rdi,[r12+1024+rax]
mov rsi,[rdi]
movzx eax,byte ptr [rsi+0xe9]
cmp eax,[rdi+8]
jne mark_next
movzx eax,byte ptr [rsi+0x68]
cmp eax,[rdi+12]
jne mark_next
mov rax,{base+0x10a1e20}
xor ecx,ecx
skip_native:
cmp rsi,[rax+rcx*8]
je mark_next
inc ecx
cmp ecx,12
jb skip_native
mov rax,[rsi+0x18]
test rax,rax
jz mark_next
test byte ptr [rax+0x16],8
jnz mark_next
cmp dword ptr [rbx+24],48
jae finish
mov rcx,rsi
xor edx,edx
mov rax,{base+0x1ba9c0}
call rax
mov eax,[rbx+24]
shl eax,4
mov [rbx+256+rax],rsi
movzx ecx,byte ptr [rsi+0xe9]
mov [rbx+264+rax],ecx
inc dword ptr [rbx+24]
mark_next:
inc r13d
jmp mark_loop
abandon:
mov qword ptr [rbx+8],0
mov dword ptr [rbx+24],0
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
