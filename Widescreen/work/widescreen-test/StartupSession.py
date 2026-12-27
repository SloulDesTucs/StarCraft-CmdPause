"""Own the experimental game session; no input simulation or display toggles."""
import sys,subprocess,time,ctypes,struct,json
from pathlib import Path
def say(s):
 # The launcher can close independently; a closed output pipe must not stop
 # the game session or the helpers that own its rendering/input hooks.
 try:print(s,flush=True)
 except (OSError,ValueError):pass
exe=Path(sys.argv[1]).resolve()
assert exe.name.lower()=='starcraft.exe' and exe.is_file(),'Choose StarCraft.exe'
def processes():
 text=subprocess.check_output(['powershell','-NoProfile','-Command',"@(Get-Process StarCraft -ErrorAction SilentlyContinue | ForEach-Object { @{pid=$_.Id;base=$_.MainModule.BaseAddress.ToInt64();version=$_.MainModule.FileVersionInfo.FileVersion} }) | ConvertTo-Json -Compress"],text=True,creationflags=0x08000000).strip()
 value=json.loads(text or '[]');return [value] if isinstance(value,dict) else value
assert not processes(),'Close StarCraft before using Play.'
launch=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else exe
direct=launch==exe
assert launch.is_file(),'Game launcher not found'
subprocess.Popen([str(launch),*(['-launch'] if direct else [])],cwd=launch.parent)
say('Starting StarCraft...' if direct else 'Waiting for StarCraft. Click Play in Battle.net to start the widescreen session.')
k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=ctypes.c_void_p
k.ReadProcessMemory.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
k.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
handle=None;children=[];logs=[]
def read(a,n):
 b=ctypes.create_string_buffer(n)
 if not k.ReadProcessMemory(handle,a,b,n,None):return None
 return b.raw
def q(a):
 b=read(a,8);return struct.unpack('<Q',b)[0] if b else 0
def alive():
 value=ctypes.c_ulong();return bool(k.GetExitCodeProcess(handle,ctypes.byref(value))) and value.value==259
def helper(name,exe,args):
 f=open('work/widescreen-test/'+name+'.log','w');logs.append(f)
 p=subprocess.Popen([str(exe),*args],stdout=f,stderr=subprocess.STDOUT,creationflags=0x08000000);children.append(p);return p
for _ in range(120 if direct else 1200):
 ps=processes()
 if len(ps)==1:
  info=ps[0];assert info['version']=='1.23.10.13515','Unsupported StarCraft version'
  handle=k.OpenProcess(0x410,False,info['pid']);base=info['base'];break
 time.sleep(.25)
assert handle,'StarCraft did not start'
try:
 renderer=None;mouse=None;minimap=None;menu_mouse=None
 for _ in range(1200):
  if not alive():raise RuntimeError('StarCraft closed during startup')
  obj=q(base+0x12CBAF0)
  if obj and q(obj)==base+0xB72068:break
  time.sleep(.05)
 else:raise RuntimeError('Renderer did not become ready')
 renderer=helper('startup-renderer',Path(sys.executable),['-u','work/widescreen-test/StartupRenderer.py'])
 native=helper('startup-map',Path('StartupMap.exe').resolve(),[])
 say('Widescreen session active. Choose single-player or LAN against computer opponents.')
 while alive():
  if renderer.poll() is not None or native.poll() is not None:raise RuntimeError('A rendering helper stopped. Close StarCraft and check the diagnostic logs.')
  obj=q(base+0xE7E4A8)
  if menu_mouse is None and obj and q(obj) and q(base+0x10B6DB8):
   menu_mouse=helper('startup-menu-mouse',Path(sys.executable),['-u','work/widescreen-test/MenuMouseSupport.py'])
  if menu_mouse is not None and menu_mouse.poll() not in (None,0):raise RuntimeError('Menu mouse correction failed. Check startup-menu-mouse.log.')
  if mouse is None and menu_mouse is not None and menu_mouse.poll()==0 and obj and q(obj) and read(base+0x106D748,4)==struct.pack('<I',3) and (read(base+0xDADDC0,4) or b'\0'*4)!=b'\0'*4:
   mouse=helper('startup-mouse',Path(sys.executable),['-u','work/widescreen-test/CenteredHudMouseTrial.py'])
   minimap=helper('startup-minimap',Path(sys.executable),['-u','work/widescreen-test/MinimapSupport.py'])
   say('Gameplay widescreen, mouse and minimap correction active.')
  if minimap is not None and minimap.poll() is not None:raise RuntimeError('The minimap helper stopped. Close StarCraft and check diagnostic logs.')
  if mouse is not None and mouse.poll() is not None:raise RuntimeError('The mouse helper stopped. Close StarCraft and check the diagnostic logs.')
  time.sleep(.2)
 say('StarCraft closed. Experimental session ended.')
except Exception as e:
 say('ERROR: '+str(e))
 # Keep helpers alive while the game owns their hooks. Never silently unload
 # only one part of a live session or terminate the user's game.
 while alive():time.sleep(.5)
 raise
finally:
 for child in children:
  try:child.wait(timeout=3)
  except subprocess.TimeoutExpired:child.terminate();child.wait()
 for f in logs:f.close()
