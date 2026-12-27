mov r11,{base}
cmp dword ptr [r11+0x106d748],3
jne original
cmp dword ptr [r11+0xe7fa7c],0
jne original
mov r11,{base+0x106ff50}
test rcx,rcx
jz release_clip
cmp rcx,r11
jne original
sub rsp,0x38
movups xmm0,[rcx]
movups [rsp+0x20],xmm0
mov r11,{base+0x12dbd20}
mov eax,[r11+8]
imul eax,eax,3
mov edx,[r11+12]
shl edx,2
sub eax,edx
cdq
mov ecx,6
idiv ecx
sub [rsp+0x20],eax
sub [rsp+0x28],eax
lea rcx,[rsp+0x20]
mov rax,{base+0x36ed40}
call rax
add rsp,0x38
ret
release_clip:
sub rsp,0x38
mov r11,{base+0x12dbd20}
mov qword ptr [rsp+0x20],0
mov rax,[r11+8]
mov [rsp+0x28],rax
lea rcx,[rsp+0x20]
mov rax,{base+0x36ed40}
call rax
mov r11,{base+0x1090613}
mov byte ptr [r11],0
add rsp,0x38
ret
original:
mov rax,{base+0x36ed40}
jmp rax