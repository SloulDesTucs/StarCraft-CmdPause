"""Queue-icon event adapter. All non-cancellation events retain native handling."""
def build(base, cancel_entry):
 return f"""
cmp word ptr [rdx+0x18],0xe
jne native
cmp qword ptr [rdx],2
jne native
movzx eax,word ptr [rcx+0x52]
cmp eax,2
jb native
cmp eax,6
ja native
mov r8,{base+0x1095864}
cmp dword ptr [r8],0
jne native
mov r8,{base+0x1067d0c}
cmp byte ptr [r8],1
jne native
mov r8,{base+0x106d748}
cmp dword ptr [r8],3
jne native
mov r8,{base+0x106fe28}
cmp byte ptr [r8],0
jne native
sub rsp,0x28
lea ecx,[rax-2]
xor edx,edx
mov rax,{cancel_entry}
call rax
mov eax,1
add rsp,0x28
ret
native:
mov rax,{base+0x3f1ef0}
jmp rax
"""


def queue_slots(read, base, accepted_handlers, control_ids=(2,3,4,5,6)):
 """Walk the native HUD list; never scan unrelated process memory."""
 node=int.from_bytes(read(base+0x10a4670,8),'little')
 seen=set();slots=[]
 while 0x10000<node<0x7fffffffffff and node not in seen and len(seen)<128:
  seen.add(node)
  try:raw=read(node,0x68)
  except (OSError,AssertionError):break
  control_id=int.from_bytes(raw[0x52:0x54],'little')
  handler=int.from_bytes(raw[0x60:0x68],'little')
  if control_id in control_ids and handler in accepted_handlers:slots.append(node+0x60)
  node=int.from_bytes(raw[:8],'little')
 return slots
