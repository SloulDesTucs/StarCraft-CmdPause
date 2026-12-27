from pathlib import Path
import sys
sys.path.insert(0,str(Path('Widescreen/work/analysis-deps').resolve()))
from keystone import *
k=Ks(KS_ARCH_X86,KS_MODE_64)
# Four-argument native resize callback; never attach a debugger or install VEH.
resize='''
push rbx
sub rsp,32
mov rbx,0x1122334455667788
call qword ptr [rbx]
cmp dword ptr [rbx+32],2
je restore
mov rax,[rbx+16]
cmp dword ptr [rax],853
jne done
mov rax,[rbx+24]
cmp dword ptr [rax],3
jne done
mov ecx,853
mov edx,480
call qword ptr [rbx+8]
mov rax,[rbx+56]
mov dword ptr [rax],0
mov rax,[rbx+104]
mov rdx,[rbx+112]
mov [rax],rdx
mov dword ptr [rbx+40],1
jmp done
restore:
mov ecx,640
mov edx,480
call qword ptr [rbx+8]
mov dword ptr [rbx+40],2
done:
add rsp,32
pop rbx
ret
'''
draw='''
mov r11,0x1122334455667788
mov rax,[r11+24]
cmp dword ptr [rax],3
je wide
jmp qword ptr [r11+72]
wide:
mov dword ptr [r11+40],1
mov rax,[r11+56]
mov dword ptr [rax],0
inc qword ptr [r11+120]
test r9,r9
jz prologue
mov r10w,[r9]
add r10w,852
mov [r9+4],r10w
mov word ptr [r9+8],853
prologue:
mov [rsp+8],rbx
push rdi
sub rsp,32
mov ebx,[rsp+80]
test ebx,ebx
jne setwide
call qword ptr [r11+80]
setwide:
mov r11,0x1122334455667788
mov ecx,853
mov edx,480
call qword ptr [r11+8]
mov r11,0x1122334455667788
mov rax,[r11+104]
mov rdx,[r11+112]
mov [rax],rdx
test ebx,ebx
jne skip
jmp qword ptr [r11+88]
skip:
jmp qword ptr [r11+96]
'''
a=bytes(k.asm(resize)[0]);d=bytes(k.asm(draw)[0]);assert len(a)<512 and len(d)<512
b=bytearray(1024);b[:len(a)]=a;b[512:512+len(d)]=d
Path('Widescreen/work/widescreen-test/startup-wide.bin').write_bytes(b)
print('Native resize and map-clip callbacks generated; no debugger hooks.')
