# This runs under the same Windows identity that encodes the movie.
Add-Type -AssemblyName Microsoft.VisualBasic
$pc = New-Object Microsoft.VisualBasic.Devices.ComputerInfo
$gpus = @(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\0*' -ErrorAction SilentlyContinue |
    ForEach-Object { $_.DriverDesc } | Where-Object { $_ })
# Readable by a standard account over SSH, unlike Get-Service. Absent on a PC without OpenSSH Server.
$sshd = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\sshd' -ErrorAction SilentlyContinue
$cpu = (Get-ItemProperty 'HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0').ProcessorNameString.Trim()
if (!(Test-Path -LiteralPath $ff)) { throw 'FFmpeg missing' }
$available = @()
foreach ($enc in 'h264_qsv','h264_amf','h264_nvenc','libx264') {
    # Listing encoders alone also lists drivers that may not be installed.
    $ErrorActionPreference = 'Continue'
    & $ff -nostdin -loglevel error -f lavfi -i 'testsrc2=size=1280x720:rate=30' -frames:v 5 -vf format=nv12 -c:v $enc -b:v 8M -f null - 2>$null
    $ok = ($LASTEXITCODE -eq 0)
    $ErrorActionPreference = 'Stop'
    if ($ok) { $available += $enc }
}
[ordered]@{
    cpu = $cpu
    graphics = $gpus
    ram_gib = [math]::Round($pc.TotalPhysicalMemory / 1GB,2)
    free_gib = [math]::Round($pc.AvailablePhysicalMemory / 1GB,2)
    encoders = $available
    ssh_autostart = if ($sshd) { $sshd.Start -eq 2 } else { $null }
} | ConvertTo-Json -Compress
