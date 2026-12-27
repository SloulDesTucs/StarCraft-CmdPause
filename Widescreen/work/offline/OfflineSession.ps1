param([Parameter(Mandatory=$true)][string]$GamePath,[Parameter(Mandatory=$true)][int]$OwnerPid,[Parameter(Mandatory=$true)][string]$StopFile)
$ErrorActionPreference='Stop'
$created=$false
$ruleName='CmdPause-Offline-'+[guid]::NewGuid().ToString('N')
try {
 $GamePath=(Resolve-Path -LiteralPath $GamePath).Path
 if([IO.Path]::GetFileName($GamePath) -ine 'StarCraft.exe'){throw 'Invalid game executable.'}
 if(Get-NetFirewallProfile -PolicyStore ActiveStore | Where-Object {-not $_.Enabled}){throw 'Windows Firewall must be enabled for offline modded play.'}
 New-NetFirewallRule -PolicyStore ActiveStore -Name $ruleName -DisplayName 'StarCraft - CmdPause offline session' -Description 'Temporary Internet-only block. LAN is not targeted. Removed when CmdPause and its game session finish.' -Direction Outbound -Action Block -Program $GamePath -RemoteAddress Internet -Protocol Any -Profile Any -Enabled True | Out-Null
 $created=$true
 $rule=Get-NetFirewallRule -PolicyStore ActiveStore -Name $ruleName
 if(($rule | Get-NetFirewallApplicationFilter).Program -ine $GamePath -or 'Internet' -notin ($rule | Get-NetFirewallAddressFilter).RemoteAddress -or $rule.Action -ne 'Block'){throw 'Offline rule verification failed.'}
 [Console]::Out.WriteLine('READY');[Console]::Out.Flush()
 while($true){
  $owner=Get-Process -Id $OwnerPid -ErrorAction SilentlyContinue
  $games=@(Get-Process StarCraft -ErrorAction SilentlyContinue | Where-Object {$_.MainModule.FileName -ieq $GamePath})
  if(((-not $owner) -or (Test-Path -LiteralPath $StopFile)) -and $games.Count -eq 0){break}
  Start-Sleep -Milliseconds 500
 }
} catch {
 [Console]::Out.WriteLine('ERROR: '+$_.Exception.Message);[Console]::Out.Flush()
 exit 1
} finally {
 if($created){Remove-NetFirewallRule -PolicyStore ActiveStore -Name $ruleName -ErrorAction Continue}
}
