using System;using System.IO;using System.Diagnostics;using System.Runtime.InteropServices;using System.Threading;
class StartupMap {
 [DllImport("kernel32",SetLastError=true)]static extern IntPtr OpenProcess(uint a,bool b,int p);
 [DllImport("kernel32")]static extern bool ReadProcessMemory(IntPtr h,IntPtr a,byte[] b,UIntPtr n,out UIntPtr d);
 [DllImport("kernel32")]static extern bool WriteProcessMemory(IntPtr h,IntPtr a,byte[] b,UIntPtr n,out UIntPtr d);
 [DllImport("kernel32")]static extern IntPtr VirtualAllocEx(IntPtr h,IntPtr a,UIntPtr n,uint t,uint p);
 [DllImport("kernel32")]static extern bool VirtualProtectEx(IntPtr h,IntPtr a,UIntPtr n,uint p,out uint old);
 [DllImport("kernel32")]static extern bool FlushInstructionCache(IntPtr h,IntPtr a,UIntPtr n);
 static IntPtr h;static byte[] R(long a,int n){var b=new byte[n];UIntPtr d;if(!ReadProcessMemory(h,new IntPtr(a),b,(UIntPtr)n,out d)||d.ToUInt64()!=(ulong)n)throw new Exception("read "+a.ToString("X"));return b;}
 static void W(long a,byte[] b){UIntPtr d;if(!WriteProcessMemory(h,new IntPtr(a),b,(UIntPtr)b.Length,out d)||d.ToUInt64()!=(ulong)b.Length)throw new Exception("write "+a.ToString("X"));}
 static long Q(long a){return BitConverter.ToInt64(R(a,8),0);}static int I(long a){return BitConverter.ToInt32(R(a,4),0);}static void Put(long a,long v){W(a,BitConverter.GetBytes(v));}
 static int Main(){try{
 var ps=Process.GetProcessesByName("StarCraft");if(ps.Length!=1)throw new Exception("One StarCraft required");var p=ps[0];if(p.MainModule.FileVersionInfo.FileVersion!="1.23.10.13515")throw new Exception("Unsupported version");long b=p.MainModule.BaseAddress.ToInt64();h=OpenProcess(0x438,false,p.Id);if(h==IntPtr.Zero)throw new Exception("Cannot access game");
 long draw=b+0x10C4498;for(int t=0;Q(draw)!=b+0x2297A0;t++){if(p.HasExited)return 0;Thread.Sleep(100);}
 long block=VirtualAllocEx(h,IntPtr.Zero,(UIntPtr)8192,0x3000,4).ToInt64();if(block==0)throw new Exception("Allocation failed");long data=block+4096;
 var code=File.ReadAllBytes("work/widescreen-test/startup-wide.bin");var marker=BitConverter.GetBytes(0x1122334455667788L);int count=0;for(int i=0;i<code.Length-7;i++){bool match=true;for(int j=0;j<8;j++)if(code[i+j]!=marker[j])match=false;if(match){Array.Copy(BitConverter.GetBytes(data),0,code,i,8);count++;}}if(count!=4)throw new Exception("Invalid handler");W(block,code);
 Put(data,b+0x620840);Put(data+8,b+0x229230);Put(data+16,b+0xDDFA98);Put(data+24,b+0x106D748);Put(data+56,b+0x12DBD20);Put(data+72,b+0x2297A0);Put(data+80,b+0x229A20);Put(data+88,b+0x2297B7);Put(data+96,b+0x2297C5);Put(data+104,draw);Put(data+112,block+512);
 uint old;if(!VirtualProtectEx(h,new IntPtr(block),(UIntPtr)4096,0x20,out old))throw new Exception("Protect failed");FlushInstructionCache(h,new IntPtr(block),(UIntPtr)code.Length);
 Console.WriteLine("Automatic map handler ready");int previous=-1;
 while(!p.HasExited){if(Q(draw)==b+0x2297A0)Put(draw,block+512);int width=I(b+0xDADDC0);if(width!=previous){Console.WriteLine("Map width="+width+" state="+I(b+0x106D748));previous=width;}Thread.Sleep(100);p.Refresh();}
 return 0;
 }catch(Exception e){Console.WriteLine("Startup map error: "+e.Message);return 1;}}
}

