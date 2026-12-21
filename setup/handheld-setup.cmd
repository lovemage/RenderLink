@echo off
rem RenderLink handheld setup in one file: the same steps as option 2 of renderlink.exe.
rem Copy it to the handheld (for example on a USB stick) and double-click it.
rem Re-running it is safe: an existing account, firewall rule and OpenSSH are kept.
set "RL_SELF=%~f0"
net session >nul 2>&1 || (powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath $env:RL_SELF" & exit /b)
powershell -NoProfile -Command "$f = [IO.File]::ReadAllText($env:RL_SELF); iex $f.Substring($f.IndexOf('#' + 'PS-START'))"
pause
exit /b
#PS-START
$ErrorActionPreference = 'Stop'
try {
$hostIP = (Read-Host 'Main PC LAN IPv4').Trim()
$ip = $null
if (!([Net.IPAddress]::TryParse($hostIP, [ref]$ip) -and $ip.AddressFamily -eq 'InterNetwork' -and
    $ip.ToString() -eq $hostIP -and $hostIP -match '^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)')) {
    throw 'Use a private LAN IPv4 address, for example 192.168.1.20'
}
'Install and auto-start OpenSSH Server. Allow TCP 22 from ' + $hostIP
'Existing firewall rules may allow other devices. Use a trusted network.'
if ((Read-Host 'Continue and create a standard RenderLink account if missing? [y/N]').Trim() -ne 'y') { return }
cmd.exe /c 'net.exe user RenderLink >nul 2>&1'
if ($LASTEXITCODE) {
    'Set a new strong RenderLink password twice. Input is hidden.'
    net.exe user RenderLink * /add
    if ($LASTEXITCODE) { throw 'Could not create the RenderLink account' }
} else {
    'Existing account kept. Verify it is a standard local user.'
}
$awakeAC = (Read-Host 'Never sleep while plugged in, so jobs can reach it after a restart? Recommended for a dedicated worker. Battery settings stay as they are. [y/N]').Trim() -eq 'y'
'Setting up OpenSSH. Windows Update may take several minutes.'
# $hostIP is parsed as a private IPv4 address by the installer. $awakeAC is $true or $false.
$cap = 'OpenSSH.Server~~~~0.0.1.0'
$fresh = !(Get-Service sshd -ErrorAction SilentlyContinue)
if ($fresh) {
    $result = Add-WindowsCapability -Online -Name $cap
    if ($result.RestartNeeded) { throw 'Restart Windows, then run setup again' }
    # Narrow the default rule only on a fresh OpenSSH installation.
    Get-NetFirewallRule -Name OpenSSH-Server-In-TCP -ErrorAction SilentlyContinue |
        Set-NetFirewallRule -RemoteAddress $hostIP
}
$rule = 'RenderLink-SSH-' + $hostIP
if (!(Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -Name $rule -DisplayName $rule -Direction Inbound -Action Allow -Protocol TCP -LocalPort 22 -RemoteAddress $hostIP | Out-Null
}
# Starts at boot without anyone signing in, so the PC can reach it after a restart.
Set-Service sshd -StartupType Automatic
Start-Service sshd
if ($awakeAC) {
    powercfg.exe /change standby-timeout-ac 0
    if ($LASTEXITCODE) { throw 'Could not change the plugged-in sleep timeout' }
    powercfg.exe /change hibernate-timeout-ac 0
    if ($LASTEXITCODE) { throw 'Could not change the plugged-in hibernate timeout' }
    'Plugged in: never sleep'
}
Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notmatch '^(127|169\.254)\.' } |
    Select-Object -ExpandProperty IPAddress
& "$env:SystemRoot\System32\OpenSSH\ssh-keygen.exe" -lf "$env:ProgramData\ssh\ssh_host_ed25519_key.pub"

'Compare this SHA256 fingerprint on the main PC before connecting.'
} catch {
    'Setup failed: ' + $_.Exception.Message
}
