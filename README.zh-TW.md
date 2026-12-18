![RenderLink](docs/assets/renderlink.png)

[English](README.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

# RenderLink

用 Windows 主機和掌機一起轉檔。RenderLink 先在兩台裝置試跑 FFmpeg 編碼器，按影片分工，再透過 SSH 收回並檢查成品。只有主機時也能使用。

**[⬇ 下載 Windows x64 版](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip)** · [安裝頁面](https://lovemage.github.io/RenderLink/#zh) · [SHA-256](https://github.com/lovemage/RenderLink/releases/latest) · [MIT](LICENSE)

> 可以直接對 AI 說「請用 RenderLink 規劃 A.mov 和 B.mp4 的轉檔。掌機在線就讓兩台分工，完成後回報驗證結果。」

![影片分派方式](docs/assets/routing.svg)

## 第一次使用

兩台 Windows x64 裝置需連上可信任的區網。主機需要 OpenSSH 用戶端及 PATH 裡的 FFmpeg、ffprobe。精靈可透過 WinGet 安裝 FFmpeg。ZIP 含 Python 與 MCP，尚未簽章。請核對 SHA-256 後，在兩台裝置完整解壓縮。

1. 主機雙擊 `renderlink.exe`，選 **1**，記下區網 IPv4。可選擇加入 PATH。停在配對提示，先去設定掌機。
2. 掌機以系統管理員身分開啟 `renderlink.exe`，選 **2**。輸入主機 IP，設定兩次專用的一般帳號密碼。精靈會安裝 OpenSSH Server、設定開機啟動並新增限制來源 IP 的防火牆規則。保留指紋畫面。
3. 回到主機同意配對，輸入掌機 IPv4，逐字核對兩邊的**完整 SHA-256 指紋**。只在 SSH 視窗輸入新設的 RenderLink 密碼，同意複製獨立版 FFmpeg。掌機平常照舊用原帳號登入。
4. 逐項輸入 Y 或 N 選擇 AI 工具，稍後也可用 **3** 註冊 AI 工具。重開 AI。PATH 更新後可登出再登入，或直接在解壓縮目錄執行 `.\renderlink.exe`。

```powershell
renderlink doctor
renderlink smoke --target worker --out check
renderlink plan A.mov B.mp4 --out exports
renderlink render A.mov B.mp4 --out exports
```

把範例檔名換成自己的影片。`plan` 只預覽分配，不傳素材。`smoke` 產生 10 秒有聲測試圖。請選不同檔名或空的輸出資料夾，程式會拒絕覆寫成品。

## 指定設備或自動分配

| `--target` | 影片分派方式 |
|---|---|
| `auto` | 略過離線或可用 RAM 少於 2 GiB 的裝置。硬體編碼優先，同級優先本機，多支影片輪流分配。 |
| `local` | 只用本機，不連 SSH。優先使用硬體，偵測不到時用 CPU。 |
| `cpu` | 指定本機 CPU 的 libx264。 |
| `gpu` | 指定本機硬體編碼，依序選 QSV、AMF、NVENC。 |
| `worker` | 只交給已配對的掌機，連不上就回報失敗。 |

兩台可同時處理不同影片，每支影片由一台完成，RAM 各自使用。支援可信任的 SDR MP4、MOV、MKV、WebM。輸出 8 位元 H.264，目標 8 Mb/s，有音訊時將第一條音軌轉為 AAC。目前不處理剪輯專案、字幕或 HDR 保留。

## Codex · Gemini CLI · Claude Code

選項 **3** 會對已安裝的用戶端註冊本機 stdio MCP 伺服器。手動安裝時選對應那一行，必要時改用執行檔完整路徑。

```powershell
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
claude mcp add --scope user renderlink -- renderlink mcp
```

AI 可呼叫 `renderlink_doctor`、`renderlink_plan`、`renderlink_render`。後兩者接受 `inputs` 絕對路徑清單、`output_dir` 和 `target`。請允許用戶端使用本機工具。`auto` 和 `worker` 可能把整支來源檔傳到已配對的掌機。素材需留在主機時選 `local`。

## 關螢幕、睡眠與中斷重試

執行任務時，程式會要求 Windows 保持工作中的裝置喚醒，螢幕仍可關閉。等候派工時可在掌機選 **4**，設定 1 至 480 分鐘。建議接電。手動睡眠、電池政策或 Modern Standby 仍可能中斷 SSH，已睡著要先喚醒。

掌機已編完但回傳中斷時，執行 `renderlink fetch JOB_ID`。主機核對 SHA-256 並完整解碼後才清理遠端工作檔。編碼中斷需另開任務。請勿公開 `.renderlink`。

<a id="manual"></a>

## 手動 SSH 設定

以下適用全新安裝。在掌機系統管理員 PowerShell 輸入主機 IPv4。若已有 SSH 帳號或防火牆規則，先讀[操作指南](docs/guide.md)，避免影響既有連線。

```powershell
$pc = Read-Host 'Main PC IPv4'
net.exe user RenderLink * /add
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Get-NetFirewallRule -Name OpenSSH-Server-In-TCP | Set-NetFirewallRule -RemoteAddress $pc -Profile Any -Enabled True
Set-Service sshd -StartupType Automatic
Start-Service sshd
Get-NetTCPConnection -LocalPort 22 -State Listen
Get-NetConnectionProfile
ipconfig
ssh-keygen.exe -lf "$env:ProgramData\ssh\ssh_host_ed25519_key.pub"
```

在主機執行以下命令，確認 `pair` 顯示的指紋與掌機相同才接受。

```powershell
$worker = Read-Host 'Handheld IPv4'
Test-NetConnection $worker -Port 22
renderlink pair $worker
renderlink doctor
```

從原始碼執行可用 Python 3.10 以上，把 `renderlink` 換成 `python renderlink.py`。MCP 另裝 `requirements-mcp.txt`。SSH 使用專用帳號密碼，Windows Hello PIN 只用於裝置登入。

## 實測範圍

已測 Intel Arc B390 QSV、本機 CPU libx264 及 ROG Xbox Ally X Radeon 890M AMF。掌機編碼 10 秒 1080p30 測試圖耗時 1.81 秒，不含傳輸及驗證。Steam Deck 尚未實測，暫不支援 SteamOS。

[Setup & troubleshooting](docs/guide.md) · [Test log](docs/validation.md) · [Codex skill](skills/renderlink/SKILL.md) · [Build](docs/build.md) · [Issues](https://github.com/lovemage/RenderLink/issues)
