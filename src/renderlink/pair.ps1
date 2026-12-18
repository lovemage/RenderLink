# The entry is generated on the host. Refuse shared administrator keys.
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if (($identity.Name.Split('\')[-1] -ine 'renderlink') -or
    ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Expected the standard RenderLink account'
}
$dir = Join-Path $HOME '.ssh'
$keys = Join-Path $dir 'authorized_keys'
if (!(Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
if ([IO.File]::GetAttributes($dir) -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected link' }
if (Test-Path -LiteralPath $keys) {
    if ([IO.File]::GetAttributes($keys) -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected link' }
    if ([IO.File]::ReadAllText($keys).Trim() -cne $entry) { throw 'Existing authorized_keys left untouched' }
} else {
    $stream = [IO.File]::Open($keys, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
    try {
        $bytes = [Text.Encoding]::ASCII.GetBytes($entry + [Environment]::NewLine)
        $stream.Write($bytes,0,$bytes.Length)
    } finally { $stream.Dispose() }
}
