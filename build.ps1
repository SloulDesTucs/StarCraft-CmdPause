param([string]$Output = "build/package")
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$root = (Get-Location).Path
$out = [IO.Path]::GetFullPath((Join-Path $root $Output))
$build = Join-Path $root 'build'
New-Item -ItemType Directory -Force $build,$out | Out-Null
$runtime = Join-Path $out 'Widescreen/runtime'
$deps = Join-Path $out 'Widescreen/work/analysis-deps'
New-Item -ItemType Directory -Force $runtime,$deps | Out-Null
$pythonZip = Join-Path $build 'python-embed.zip'
Invoke-WebRequest 'https://www.python.org/ftp/python/3.14.10/python-3.14.10-embed-amd64.zip' -OutFile $pythonZip
if ((Get-FileHash $pythonZip -Algorithm SHA256).Hash -ne '90905E64A840557D8C1BC4F5B74DB3D7EE85E3FFB217611CAC1C7813ACEA4159') { throw 'Python archive hash mismatch' }
Expand-Archive -LiteralPath $pythonZip -DestinationPath $runtime -Force
[IO.File]::WriteAllText((Join-Path $runtime 'python314._pth'), "python314.zip`nDLLs`n.`n../work/analysis-deps`n", [Text.Encoding]::ASCII)
$wheel = Join-Path $build 'keystone.whl'
Invoke-WebRequest 'https://files.pythonhosted.org/packages/a4/8d/58471cb026de45397b29ba4b37ae3e20b434fae14c4b92fd3e9771a7bac8/keystone_engine-0.9.2-py2.py3-none-win_amd64.whl' -OutFile $wheel
if ((Get-FileHash $wheel -Algorithm SHA256).Hash -ne 'C91DB1FF16D9D094E00D1827107D1B4AFD5E63CE19B491A0140E660635000E8B') { throw 'Keystone wheel hash mismatch' }
python -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" $wheel $deps
if ($LASTEXITCODE -ne 0) { throw 'Keystone extraction failed' }
Copy-Item -Path 'Widescreen/work/*' -Destination (Join-Path $out 'Widescreen/work') -Recurse -Force
Copy-Item -Path 'licenses' -Destination $out -Recurse -Force
Copy-Item -LiteralPath 'licenses/Keystone-Python.txt' -Destination (Join-Path $out 'Widescreen/Keystone-LICENSE.txt') -Force
Copy-Item -LiteralPath 'README.txt','CHANGELOG.txt','LICENSE' -Destination $out -Force
Push-Location $out
try {
 & (Join-Path $runtime 'python.exe') (Join-Path $root 'tools/build-startup-wide.py')
 if ($LASTEXITCODE -ne 0) { throw 'Native callback build failed' }
 $compiler = 'C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe'
 & $compiler /nologo /target:winexe /platform:x64 "/out:$out\StartupMap.exe" "$root\Widescreen\work\widescreen-test\StartupMap.cs"
 if ($LASTEXITCODE -ne 0) { throw 'StartupMap compilation failed' }
 & $compiler /nologo /target:winexe /platform:x64 /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll "/resource:$root\src\launcher\native-command-map.txt,NativeCommands" "/win32manifest:$root\Widescreen\work\widescreen-test\launcher.manifest" "/out:$out\StarCraft - CmdPause.exe" "$root\src\launcher\BroodWarPauseLauncher.cs" "$root\src\launcher\BattlecruiserSchematic.cs"
 if ($LASTEXITCODE -ne 0) { throw 'Launcher compilation failed' }
} finally { Pop-Location }
Write-Output "Built package at $out"

