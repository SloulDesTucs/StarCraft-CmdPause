"""Run native research/upgrade acceptance without enqueuing a duplicate command."""
from training_callback import build as build_training
HANDLERS={0x30:0x378a80,0x31:0x379d50,0x32:0x37a500,0x33:0x379dd0}

def build(base,data,opcode):
 handler=HANDLERS[opcode]
 s=build_training(base,data)
 s=s.replace('cmp cx,105\nja passthrough', '' if opcode in (0x31,0x33) else 'cmp cx,255\nja passthrough')
 s=s.replace('mov byte ptr [rsp+0x40],31',f'mov byte ptr [rsp+0x40],{opcode}')
 s=s.replace(f'mov rax,{base+0x376bd0}',f'mov rax,{base+handler}')
 return s

def build_event(base,research_cancel,upgrade_cancel):
 return f"""
cmp word ptr [rdx+0x18],0xe
jne native
cmp qword ptr [rdx],2
jne native
cmp word ptr [rcx+0x52],15
jne native
mov rax,{base+0x1095864}
cmp dword ptr [rax],0
jne native
mov rax,{base+0x1067d0c}
cmp byte ptr [rax],1
jne native
mov rax,{base+0x106d748}
cmp dword ptr [rax],3
jne native
mov rax,{base+0x106fe28}
cmp byte ptr [rax],0
jne native
mov rax,{base+0x10a3979}
movzx eax,byte ptr [rax]
cmp eax,7
je research
cmp eax,8
jne native
mov rax,{upgrade_cancel}
jmp cancel
research:
mov rax,{research_cancel}
cancel:
sub rsp,0x28
xor ecx,ecx
xor edx,edx
call rax
mov eax,1
add rsp,0x28
ret
native:
mov rax,{base+0x3f1ef0}
jmp rax
"""
