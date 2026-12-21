# Pairing and troubleshooting

[English](../README.md) · [繁體中文](../README.zh-TW.md) · [简体中文](../README.zh-CN.md) · [日本語](../README.ja.md) · [한국어](../README.ko.md)

## What travels over the LAN

Only the PC initiates connections. A paired device receives an SSH public key restricted to the PC's source IP. RenderLink uses SSH and SFTP via scp, with a pinned Ed25519 host key. The worker is a **standard Windows account** with normal shell access. The key restriction disables forwarding and terminal allocation, but the key still permits commands under that account. Protect the private key and the PC. No external relay or cloud upload is required.

Use a trusted home LAN with client isolation disabled and reserve both IPv4 addresses in DHCP. Keep SSH off the public internet. No port forwarding is needed. The browser downloads a ZIP. Only the locally launched setup program configures Windows.

## Before pairing

- Verify the release ZIP with `Get-FileHash .\RenderLink-Windows-x64.zip` and compare the full hash against the release. Extract to a permanent user-owned folder. The Windows executable is unsigned.
- Pick the Wi-Fi or Ethernet IPv4 displayed by setup, excluding VPN and virtual interfaces. The worker accepts a single RFC1918 address for the main PC.
- The host needs OpenSSH Client including ssh-keyscan, ssh-keygen and scp. Use a current standalone Windows FFmpeg build with ffprobe on PATH. A shared build can require additional DLLs. Install dependencies separately on the worker if needed.
- Option 2 requires administrator privileges on the worker. Option 1 runs as the normal user on the PC. The new password is for the worker's RenderLink account only. Input remains hidden. Do not send the password or private key to an assistant. You can continue to play under your normal desktop login.
- If Windows asks for a restart during the OpenSSH installation, restart and rerun option 2. Record the fingerprint before pairing. `ssh-keygen.exe -lf` uses a lowercase L followed by F. Read the **.pub** file only.

## An existing SSH installation

Preserve existing accounts and rules. Skip account creation if an existing RenderLink user is already a standard account you control. Check the profile and scope before changing any firewall rules. The wizard adds a separate rule for the specified address. Existing rules may still allow other addresses. On a fresh installation it also narrows the default OpenSSH rule.

```powershell
Get-Service sshd
Get-NetTCPConnection -State Listen -LocalPort 22
Get-NetConnectionProfile
Get-NetFirewallRule -Name '*SSH*' | Format-Table Name,Enabled,Profile,Action
Get-NetFirewallRule -Name '*SSH*' | Get-NetFirewallAddressFilter
```

If the network profile is Public, a Private-only rule does not apply. Keep the firewall on. Add a rule scoped to the main PC if it is missing.

```powershell
$pc = Read-Host 'Main PC IPv4'
New-NetFirewallRule -Name "RenderLink-SSH-$pc" -DisplayName "RenderLink-SSH-$pc" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 22 -RemoteAddress $pc
```

Test the port from the main PC. ICMP ping can fail even when SSH works. A changed host key blocks connection. Verify the new fingerprint directly on the handheld before replacing the pin. The wizard refuses to replace unrelated authorized keys. For a changed PC address, update only its matching firewall rule and the source restriction of its key on the worker.

## Command line and AI

Use `renderlink doctor` to see the two encoder lists. Run `renderlink plan A.mp4 B.mov --out exports` to preview. Use `renderlink render A.mp4 B.mov --out exports` to start. The device list is checked again, so assignments can change. Explicit `cpu`, `gpu` and `local` targets do not contact the worker. Each command starts at most one queue per device. Running separate commands can oversubscribe a machine.

The wizard registers each selected client at user scope via its installed CLI. To register manually, use the commands in the README. Use a trusted working directory and restart the client. Confirm local tool permissions as prompted. Clients may impose their own timeouts on long synchronous jobs. The CLI is an alternative for long encodes.

```json
{
  "inputs": ["C:\\Video\\A.mov", "C:\\Video\\B.mp4"],
  "output_dir": "C:\\Video\\exports",
  "target": "auto"
}
```

Pass this object to `renderlink_plan`, then to `renderlink_render` after approving the transfer. Check `ok` and each job's result. The MCP interface has access to local video files with your account permissions. Only enable it in trusted clients. Do not enable blanket tool approval. The optional Codex skill can be copied from `skills/renderlink` into your user skills folder.

## Power and connectivity

An SSH session alone does not guarantee wakefulness. While transferring, encoding and validating, RenderLink uses [Windows execution state requests](https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate) on active devices. Closing the session releases the request when the worker's helper exits. Remote requests use a separate SSH channel with keepalives. Option 4 runs a timed request on the device where you open it. It does not change the permanent power plan. Option 2 can instead set the worker's plugged-in sleep and hibernate timeouts to never, so it stays reachable after a restart. Battery timeouts are not changed. The screen can turn off. Keep both devices on AC with unobstructed cooling.

Manual sleep, loss of power and [Modern Standby](https://learn.microsoft.com/windows-hardware/design/device-experiences/modern-standby-network-connectivity) can interrupt communication. Wake the device before sending work. There is no remote wake feature. After a restart the worker is reachable before anyone signs in, provided `sshd` starts automatically. `renderlink doctor` adds a `warning` to the worker when it does not. If the worker fails detection, auto uses an eligible local encoder. A failure during an active job is reported rather than silently starting a second encode.

If the port answers but every login ends in `Connection reset`, or jobs report `Worker power request failed`, the worker account may be locked. Windows 11 locks an account for 10 minutes after 10 failed logons by default. Up to 0.3.1 every captured shot caused one failed logon, because a new Chrome or Edge profile tests for a blank Windows password. Wait 10 minutes and update RenderLink. `net accounts` on the worker shows the lockout settings.

## Retry and removal

Completed files survive a failed retrieval. After reconnecting, run `renderlink fetch JOB_ID` from the same installation. This retries the transfer from the beginning. If encoding itself failed, review the worker's `RenderLink\jobs\JOB_ID` folder under its profile and remove only that failed job once it is no longer active. Never publish `.renderlink`, private keys, job records, logs or source footage.

To disconnect, use `codex mcp remove renderlink`, `gemini mcp remove --scope user renderlink` or `claude mcp remove --scope user renderlink`. Remove the program folder from user PATH. Remove the matching RenderLink public-key line in the worker account's `.ssh\authorized_keys` and only the RenderLink firewall rule you created. Review retained files before removing a dedicated account. Preserve shared OpenSSH installations. Removing the host app alone does not revoke keys.

[Windows OpenSSH installation](https://learn.microsoft.com/windows-server/administration/openssh/openssh_install_firstuse) · [Key management](https://learn.microsoft.com/windows-server/administration/openssh/openssh_keymanagement) · [Codex](https://developers.openai.com/codex/mcp/) · [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/) · [Claude Code](https://code.claude.com/docs/en/mcp)
