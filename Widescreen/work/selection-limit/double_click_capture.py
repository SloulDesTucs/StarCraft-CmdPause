from automatic_callbacks import build_capture

def build_double_capture(base,data,forward):
 s=build_capture(base,data)
 s=s.replace('inc qword ptr [rbx]\n'+f'mov rax,{base+0x4172b0}',f'mov rax,{forward}',1)
 s=s.replace('mov [rsp+0x20],rax',"""mov [rsp+0x20],rax
cmp dword ptr [rbx+0xd000],0
je double_return
dec dword ptr [rbx+0xd000]
jnz double_return
inc qword ptr [rbx]""",1)
 s=s.replace(f'mov rcx,{base+0x10b0d20}',f"""mov r10,{base+0xed3bc0}
mov eax,[r10]
mov [rbx+24],ax
mov edx,[r10+4]
mov [rbx+26],dx
mov r10,{base+0xdaddc0}
add eax,[r10]
add edx,[r10+4]
mov [rbx+28],ax
mov [rbx+30],dx
lea rcx,[rbx+24]""")
 s=s.replace('mov [rsp+0x28],rcx',f"""mov r10,{base+0x10a1e20}
mov r10,[r10]
test r10,r10
jz next
movzx eax,word ptr [r10+0x8c]
cmp word ptr [rcx+0x8c],ax
jne next
mov [rsp+0x28],rcx""")
 s=s.replace('mov rax,[rsp+0x20]','double_return:\nmov rax,[rsp+0x20]')
 return s


def build_ctrl_capture(base, data):
 s=build_capture(base,data)
 s=s.replace('mov [rsp+0x20],rax',f"""mov [rsp+0x20],rax
mov ecx,0x11
mov rax,{base+0x2f1610}
call rax
test eax,eax
jz normal_drag
mov ecx,0x10
mov rax,{base+0x2f1610}
call rax
test eax,eax
jnz normal_drag
mov r10,{base+0x10b0d20}
movsx eax,word ptr [r10+4]
movsx edx,word ptr [r10]
sub eax,edx
cmp eax,4
jg normal_drag
cmp eax,-4
jl normal_drag
movsx eax,word ptr [r10+6]
movsx edx,word ptr [r10+2]
sub eax,edx
cmp eax,4
jg normal_drag
cmp eax,-4
jl normal_drag
mov dword ptr [rbx+0xd000],3
jmp done
normal_drag:
""",1)
 # An empty-ground click leaves the native selection intact. Keep its epoch too.
 s=s.replace('release:\nmov [rbx+8],edi',f"""release:
 mov [rsp+0x28],edi
 test r13d,r13d
 jnz commit_capture
 mov rsi,{base+0x10a1e20}
 lea rdi,[rbx+0xc000]
 mov ecx,12
 repe cmpsq
 jne commit_capture
 mov rcx,r12
 mov rax,{base+0x1b9ba0}
 call rax
 dec qword ptr [rbx]
 jmp preserve_return
commit_capture:
mov edi,[rsp+0x28]
mov [rbx+8],edi""")
 s=s.replace('mov rax,[rsp+0x20]','preserve_return:\nmov rax,[rsp+0x20]')
 return s


def build_shift_capture(base,data):
 s=build_ctrl_capture(base,data)
 # Preserve the pre-click native selection before the engine toggles its slots.
 s=s.replace('inc qword ptr [rbx]',f"""mov dword ptr [rbx+0xf020],0
mov [rsp+0x28],rcx
mov rsi,{base+0x10a1e20}
lea rdi,[rbx+0xf100]
mov ecx,12
rep movsq
mov rcx,[rsp+0x28]
inc qword ptr [rbx]""",1)
 s=s.replace('mov [rsp+0x20],rax',f"""mov [rsp+0x20],rax
mov ecx,0x10
mov rax,{base+0x2f1610}
call rax
test eax,eax
jz ordinary_click
mov ecx,0x11
mov rax,{base+0x2f1610}
call rax
test eax,eax
jnz ordinary_click
mov r10,{base+0x10b0d20}
movsx ecx,word ptr [r10]
movsx edx,word ptr [r10+2]
movsx eax,word ptr [r10+4]
sub eax,ecx
cmp eax,4
jg shift_drag
cmp eax,-4
jl shift_drag
movsx eax,word ptr [r10+6]
sub eax,edx
cmp eax,4
jg shift_drag
cmp eax,-4
jl shift_drag
mov rax,{base+0x418540}
call rax
mov [rbx+0xf008],rax
test rax,rax
jz empty_shift
mov rcx,rax
mov rax,{base+0x1c6410}
call rax
mov [rbx+0xf010],eax
mov rcx,[rbx+0xf008]
mov rax,{base+0x1c7690}
call rax
mov [rbx+0xf014],eax
mov rcx,[rbx+0xf008]
mov rax,{base+0x10908e0}
movzx edx,byte ptr [rax]
mov rax,{base+0x1c7ca0}
call rax
mov [rbx+0xf018],eax
inc qword ptr [rbx+0xf000]
empty_shift:
dec qword ptr [rbx]
jmp preserve_return
shift_drag:
mov dword ptr [rbx+0xf020],1
ordinary_click:
""",1)
 s=s.replace('release:',"""release:
cmp dword ptr [rbx+0xf020],1
jne normal_release
mov [rbx+0xf024],r13d
mov rcx,r12
mov rax,"""+str(base+0x1b9ba0)+"""
call rax
inc qword ptr [rbx+0xf000]
dec qword ptr [rbx]
jmp preserve_return
normal_release:""",1)
 return s
