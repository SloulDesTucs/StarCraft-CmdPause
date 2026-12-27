test rcx,rcx
jz original
mov r11,{base}
mov rax,[rsp]
sub rax,r11
cmp rax,0x607a5b
jne original
mov eax,[r11+0x106d748]
cmp eax,3
je gameplay_state
cmp eax,2
je eligible_screen
cmp eax,4
jne original
jmp eligible_screen
gameplay_state:
cmp dword ptr [r11+0xe7fa7c],0
jne original
eligible_screen:
cmp dword ptr [r11+0x12dbd2c],0
jle original
push rbx
sub rsp,0x60
mov rbx,rcx
mov qword ptr [rsp+0x20],0
mov rcx,{hwnd}
lea rdx,[rsp+0x20]
mov rax,{clientToScreen}
call rax
test eax,eax
jz unchanged
mov r11,{base}
mov r8d,[r11+0x12dbd28]
mov r9d,[r11+0x12dbd2c]
lea eax,[r8+r8*2]
mov edx,r9d
shl edx,2
sub eax,edx
jle unchanged
cdq
mov ecx,6
idiv ecx
mov r10d,eax
mov eax,[rbx]
sub eax,[rsp+0x20]
cmp eax,r10d
jne unchanged
mov eax,[rbx+4]
sub eax,[rsp+0x24]
test eax,eax
jne selection
mov eax,[rbx+8]
sub eax,[rsp+0x20]
mov edx,r8d
sub edx,r10d
cmp eax,edx
jne selection
mov eax,[rbx+12]
sub eax,[rsp+0x24]
cmp eax,r9d
je widen
selection:
mov eax,[rbx]
sub eax,[rsp+0x20]
cmp eax,[r11+0xe7e468]
jne unchanged
mov eax,[rbx+4]
sub eax,[rsp+0x24]
cmp eax,[r11+0xe7e46c]
jne unchanged
mov eax,[rbx+8]
sub eax,[rsp+0x20]
cmp eax,[r11+0xe7e470]
jne unchanged
mov eax,[rbx+12]
sub eax,[rsp+0x24]
cmp eax,[r11+0xe7e474]
jne unchanged
widen:
movups xmm0,[rbx]
movups [rsp+0x30],xmm0
mov eax,[rsp+0x20]
mov [rsp+0x30],eax
add eax,r8d
mov [rsp+0x38],eax
lea rcx,[rsp+0x30]
mov rax,{original}
call rax
add rsp,0x60
pop rbx
ret
unchanged:
mov rcx,rbx
add rsp,0x60
pop rbx
original:
mov rax,{original}
jmp rax
