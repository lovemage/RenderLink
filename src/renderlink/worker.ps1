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
