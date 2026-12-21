<p align="center">
  <img src="docs/assets/renderlink.png" alt="RenderLink：Windows 主機和掌機透過區網一起分擔影片轉檔">
</p>

<h3 align="center">掌機和閒置電腦別放著，讓它們幫你轉檔。</h3>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml"><img src="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/lovemage/RenderLink/releases/latest"><img src="https://img.shields.io/github/v/release/lovemage/RenderLink?color=ffa568" alt="Release"></a>
  <img src="https://img.shields.io/badge/Windows-x64-0078D4?logo=windows&logoColor=white" alt="Windows x64">
  <img src="https://img.shields.io/badge/MCP-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Gemini%20CLI-6E56CF" alt="MCP：Claude Code、Codex、Gemini CLI">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT"></a>
</p>

<p align="center">
  <b>比只用 CPU 快 1.9 倍</b> · <b>整批交給掌機，主機照常剪片或玩遊戲</b> · <b>對 AI 助理說一句話就能開始</b>
</p>

<p align="center">
  語言：<a href="README.md">English</a> · <b>繁體中文</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip"><b>⬇ 下載 Windows x64 版</b></a> ·
  <a href="#快速開始">快速開始</a> · <a href="#實測數據">實測數據</a> · <a href="#運作方式">運作方式</a> ·
  <a href="#交給-ai-助理">AI 助理</a> · <a href="#常見問題">常見問題</a>
</p>

---

一批影片只在一台電腦上轉，就只能一支接一支排隊；旁邊的 ROG Ally、舊筆電或第二台桌機，硬體編碼器卻閒著沒用。RenderLink 先在兩台裝置實測 FFmpeg 編碼器，透過 SSH 按影片分工、兩邊同時轉檔，每支 MP4 驗證通過才放進你的資料夾。不上傳雲端、不需註冊帳號，只有一台電腦也能使用。

> 可以直接對 AI 說：「請用 RenderLink 規劃 A.mov 和 B.mp4 的轉檔。掌機在線就讓兩台分工，完成後回報驗證結果。」

## 從這裡開始

| 你的設備 | 看這裡 |
|---|---|
| **只有一台 Windows 電腦** | [快速開始](#快速開始)的第 1 和第 5 步。`--target local` 會自動選 QSV、AMF 或 NVENC，不用 SSH。 |
| **電腦＋Windows 掌機或閒置電腦** | [快速開始](#快速開始)：配對一次，之後每批影片都能兩台一起轉。 |
| **Claude Code、Codex 或 Gemini CLI** | [交給 AI 助理](#交給-ai-助理)。 |
| **想用 uv 安裝，不下載 ZIP** | [用 uv 安裝](#用-uv-安裝)。 |
| **想先看效果** | [實測數據](#實測數據)。 |

## 快速開始

兩台都是 Windows x64，連在可信任的區網。主機需要 OpenSSH 用戶端，以及 PATH 裡的 FFmpeg 和 ffprobe（精靈可透過 WinGet 安裝 FFmpeg）。

**1 · 下載。** 下載 [ZIP](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip)，核對 [SHA-256](https://github.com/lovemage/RenderLink/releases/latest)，在兩台裝置上完整解壓縮。ZIP 尚未簽章，內含 Python 與 MCP。

**2 · 主機。** 雙擊 `renderlink.exe`，選 **1**，記下區網 IPv4。可選擇加入 PATH。停在配對提示，先去設定掌機。

**3 · 掌機。** 以系統管理員身分開啟 `renderlink.exe`，選 **2**。輸入主機 IP，為專用的一般帳號設定兩次密碼。精靈會安裝 OpenSSH Server、設定開機啟動，並新增只允許你主機連線的防火牆規則。保留指紋畫面。不想把 RenderLink 放到掌機的話，把 [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd) 複製到掌機（例如用 USB 隨身碟），雙擊後在系統管理員權限提示按「是」。它會問同樣的問題、做和選項 **2** 相同的步驟。

**4 · 配對。** 回到主機同意配對，輸入掌機 IPv4，逐字核對**完整的 SHA-256 指紋**。在 SSH 提示輸入新設的 RenderLink 密碼，同意複製獨立版 FFmpeg。掌機平常照舊用原帳號登入。接著選擇要註冊的 AI 工具，之後也可以用選項 **3** 再註冊。

**5 · 轉檔。**

```powershell
renderlink doctor                                   # 查看每台裝置能用的編碼器
renderlink smoke --target worker --out check        # 產生 10 秒有聲測試圖
renderlink plan   A.mov B.mp4 --out exports         # 預覽分工，不傳送素材
renderlink render A.mov B.mp4 --out exports         # 轉檔、取回、驗證
```

把範例檔名換成自己的影片。請用空的輸出資料夾或不同檔名，程式不會覆寫既有檔案。PATH 更新後請登出再登入，或在解壓縮資料夾執行 `.\renderlink.exe`。

## 實測數據

4 支 60 秒 1080p60 影片（每支 290 MB，40 Mb/s H.264＋AAC），轉成 H.264 8 Mb/s（`--quality share`）。以下是整批完成的實際時間，**已包含**區網傳輸、SHA-256 核對和完整解碼驗證。

| 在哪裡轉 | `--target` | 整批耗時 | 對比只用 CPU |
|---|---|---:|---:|
| 主機 CPU（Core Ultra X7 358H，libx264） | `cpu` | 151 秒 | 1.0× |
| 只用掌機（ROG Xbox Ally X，Radeon 890M AMF） | `worker` | 141 秒 | 1.1× |
| 主機 GPU（Intel Arc B390 QSV） | `local` | 88 秒 | 1.7× |
| **兩台自動分工**（QSV＋AMF） | `auto` | **80 秒** | **1.9×** |

數據代表的意思：

- 主機沒有硬體編碼器時，加上掌機大約能把整批時間減半。
- 只用掌機也比主機 CPU 快，所以 `--target worker` 可以把整批交給掌機，主機空出來剪片或玩遊戲。
- 主機已經有快的 GPU 時，掌機能再快約 10%。單支影片純 QSV 編碼只要 9.2 秒，其餘時間大多花在驗證，所以驗證是下一個要加速的地方。

### 單支影片

一次只轉一支，素材格式相同，同樣從下指令算到成片驗證完、回到電腦：

| 片長 | 主機 CPU | 主機 GPU（QSV） | 只用掌機 |
|---|---:|---:|---:|
| 15 秒 | 10.2 秒 | 7.6 秒 | 24.9 秒 |
| 60 秒 | 35.2 秒 | 21.6 秒 | 44.8 秒 |
| 180 秒 | 104.1 秒 | 60.2 秒 | 97.2 秒 |

上傳 289 MB 只花 7.6 秒，網路不是瓶頸。掌機每個任務約有 18 秒固定成本（SSH 連線、防睡眠請求、編碼器偵測和驗證）。單支影片的話，片長大約 2 分鐘以上，掌機才會比只有 CPU 的主機快；主機有硬體編碼器時，單支影片都是主機比較快。所以單支短片留在主機轉就好，掌機適合一次轉一批，或想讓主機空出來的時候。

這是在一組家用設備上用合成測試影片跑出的結果，實際速度會因來源編碼、網路和電源設定而不同。可以用同樣的指令拿自己的影片比較。詳細記錄見[測試記錄](docs/validation.md)。

## 運作方式

![影片分派方式](docs/assets/routing.svg)

| 步驟 | 做了什麼 |
|---|---|
| **偵測** | 每台裝置用 QSV、AMF、NVENC 和 libx264 實際編碼 5 張測試畫面，只採用真的能跑的編碼器，同時量測可用 RAM。 |
| **分派** | 硬體編碼優先，同級優先本機。長的影片先分，每支交給目前累計總長度最少的裝置。離線或可用 RAM 少於 2 GiB 的裝置會被略過。 |
| **傳輸** | 整支影片透過 SSH 傳給已配對的掌機。主機金鑰固定為 Ed25519，登入金鑰只允許你主機的 IP 使用。 |
| **轉檔** | 每台裝置一條佇列，同時進行。一支影片只由一台處理。 |
| **驗證** | 收回的 MP4 必須符合 SHA-256，影像是 H.264，音訊和長度正確，並且能從頭到尾完整解碼。 |
| **清理** | 主機的成品驗證通過後，才刪除掌機上的工作檔。 |

**不上雲端、不覆寫檔案、不共用管理員帳號；你手上的成品驗證通過前，掌機上的檔案一個都不刪。**

### 指定設備或自動分配

| `--target` | 影片分派方式 |
|---|---|
| `auto` | 略過離線或可用 RAM 少於 2 GiB 的裝置。硬體編碼優先，同級優先本機，讓各裝置分到的總長度差不多。 |
| `local` | 只用本機，不連 SSH。優先使用硬體，偵測不到時用 CPU。 |
| `cpu` | 指定本機 CPU 的 libx264。 |
| `gpu` | 指定本機硬體編碼，依序選 QSV、AMF、NVENC。 |
| `worker` | 只交給已配對的掌機，連不上就回報失敗。 |

支援可信任的 SDR MP4、MOV、MKV、WebM。輸出 8 位元 H.264，有音訊時將第一條音軌轉為 AAC。`--quality` 決定碼率控制：

| `--quality` | 碼率控制 |
|---|---|
| `share` | 8 Mb/s，適合預覽和快速上傳 |
| `high`（預設） | 各裝置編碼器用固定畫質：libx264 CRF 18、QSV 20、AMF CQP 18/20/22、NVENC CQ 19 |
| `master` | 每台都用 libx264 CRF 14 `slow`，適合之後還要再剪輯的檔案 |

### 渲染 WebGL 鏡頭

`renderlink capture <bundle> shots.json --out <folder>` 會把靜態網頁（例如 Three.js 場景）逐格渲染成影片，可以在掌機（`--target worker`，預設）、這台電腦（`local`）或兩台一起（`auto`）跑。畫面直接從瀏覽器送進 libx264，CRF 0–18。網頁要符合的格式，以及為什麼預設交給掌機（測試時這台電腦的瀏覽器渲出來會偏色），請看 [docs/capture.md](docs/capture.md)。

### 渲染 HyperFrames 專案

`renderlink hyperframes <專案資料夾> -o out.mp4` 用 HyperFrames 內建的分散式渲染，把專案切成多段，由本機和掌機一起算（預設 `--target auto`），最後在本機合併成一支影片。兩台使用相同版本的 Node、producer 和 headless 瀏覽器（掌機第一次使用時自動安裝，每種工具只保留最近使用的 2 個版本）；FFmpeg 須與本機相同，配對時已設定好，這個指令只比對。每段都用軟體繪圖算，兩台算出的畫面非常接近。詳見 [docs/hyperframes.md](docs/hyperframes.md)。

## 交給 AI 助理

選項 **3** 會對找到的用戶端註冊本機 stdio MCP 伺服器。手動註冊的指令如下：

```powershell
claude mcp add --scope user renderlink -- renderlink mcp
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
```

`renderlink` 不在 PATH 時，請改用執行檔的完整路徑。AI 可呼叫 `renderlink_doctor`、`renderlink_plan`、`renderlink_render`、`renderlink_capture`、`renderlink_hyperframes`。plan 和 render 接受 `inputs` 絕對路徑清單、`output_dir`、`target` 和 `quality`。capture 接受 `bundle_dir`、`shots` 和 `output_dir`，預設把網頁資料夾送到掌機。請允許用戶端使用本機工具。`auto` 和 `worker` 可能把整支來源檔傳到已配對的掌機，素材需留在主機時請選 `local`。另附 [Codex skill](skills/renderlink/SKILL.md)。

## 用 uv 安裝

不想下載 ZIP 的話，裝好 [uv](https://docs.astral.sh/uv/) 後執行下列指令，`renderlink` 會加入 PATH，並內含 Python 與 MCP。配對資料存放在 `%USERPROFILE%\.renderlink`。在掌機上以系統管理員身分執行 `renderlink setup` 並選 **2**。

```powershell
uv tool install git+https://github.com/lovemage/RenderLink
renderlink setup
```

也可以不安裝，直接註冊 MCP 伺服器：

```powershell
claude mcp add --scope user renderlink -- uvx --from git+https://github.com/lovemage/RenderLink renderlink mcp
```

從原始碼執行時，把 `renderlink` 換成 `python renderlink.py`（Python 3.10 以上），MCP 另裝 `requirements-mcp.txt`。

## 支援的硬體

| 硬體 | 編碼器 | 狀態 |
|---|---|---|
| Intel Arc B390（Core Ultra X7 358H） | `h264_qsv` | 已實測 |
| ROG Xbox Ally X（Radeon 890M） | `h264_amf` | 已實測 |
| 任何 x64 CPU | `libx264` | 已實測 |
| NVIDIA GeForce / RTX | `h264_nvenc` | 可偵測，尚未實機測試 |
| 其他 Windows 10/11 x64 電腦當 worker | 以上任一種 | 理論上可用，歡迎回報 |
| 安裝 Windows 的 Steam Deck | `h264_amf` | 尚未測試 |
| SteamOS、Linux、macOS | | 不支援 |

在其他設備上試過了嗎？歡迎[開 issue](https://github.com/lovemage/RenderLink/issues) 附上 `renderlink doctor` 的輸出，我們會加進這張表。

## 關螢幕、睡眠與中斷重試

執行任務時，程式會要求 Windows 保持工作中的裝置喚醒，螢幕仍可關閉。等候派工時可在掌機選 **4**，設定 1 至 480 分鐘。建議接電。手動睡眠、電池政策或 Modern Standby 仍可能中斷 SSH，已睡著要先喚醒。

掌機已編完但回傳中斷時，執行 `renderlink fetch JOB_ID`。主機核對 SHA-256 並完整解碼後才清理遠端工作檔。編碼中斷需另開任務。請勿公開 `.renderlink`。

## 重開機之後

兩次任務之間，掌機上不會常駐任何 RenderLink 程式。每批影片都是主機透過 SSH 連進來執行，所以掌機只需要 OpenSSH Server 服務；這個服務開機就會啟動，不用有人登入。

- **SSH 要設成開機自動啟動。** 選項 **2** 會幫你設定。掌機的 SSH 若是手動啟動，`renderlink doctor` 會顯示 `warning`。要修正的話，在掌機以系統管理員身分重跑選項 **2**，既有帳號和防火牆規則都會保留。也可以在掌機再雙擊一次 [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd)（見步驟 3）。
- **睡眠。** RenderLink 沒辦法叫醒睡著的掌機。在選項 **2** 對「接電時永不睡眠」回答 **Y**，或在轉檔前用選項 **4**。用電池時的設定不會被改動。
- **兩台的 IP 要固定。** 配對綁定掌機的 IP，掌機也只接受來自主機 IP 的金鑰。請在路由器的 DHCP 設定保留這兩個位址。如果其中一個變了，請看[操作指南](docs/guide.md#an-existing-ssh-installation)。
- **轉檔途中重開機**會中斷那支影片。如果掌機已經先編完，用 `renderlink fetch JOB_ID` 取回；沒編完就重新執行一次任務。

<a id="manual"></a>

## 手動 SSH 設定

<details>
<summary>不用選項 2，改為手動設定掌機</summary>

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

SSH 使用專用帳號密碼，Windows Hello PIN 只用於裝置登入。

</details>

## 常見問題

**影片會離開我的網路嗎？**
不會。影片只會透過區網 SSH 傳給你配對的那台掌機。`--target local`、`cpu`、`gpu` 完全不會建立 SSH 連線。

**一支很長的影片能拆給兩台一起轉嗎？**
不行。一支影片由一台裝置處理，多支影片的批次才會用到第二台。

**我的主機已經有很快的 GPU，還值得用嗎？**
可以多一條佇列（上面的實測快約 10%），或用 `--target worker` 把整批交給掌機，主機空出來做別的事。

**支援哪些格式和設定？**
輸入：SDR 的 MP4、MOV、MKV、WebM。輸出：H.264＋AAC，可選 `share`（8 Mb/s）、`high`（固定畫質，預設）或 `master`（libx264 CRF 14）。目前還不支援 HDR、字幕和 HEVC/AV1。

**我常剪一分鐘的短片，要交給掌機嗎？**
一次一支的話不用。60 秒的片在有 QSV 的主機上 22 秒完成，交給掌機含傳輸要 45 秒。一次丟一批，或想讓主機空出來時再交給掌機。詳見[單支影片](#單支影片)。

**會覆寫我的檔案嗎？**
絕對不會。輸出檔名已存在時會直接拒絕，原始檔也不會被修改。

**ZIP 沒有簽章，安全嗎？**
可以核對發佈頁上的 SHA-256，或用 [uv](#用-uv-安裝) 從原始碼安裝，先讀過程式碼。整個專案大約 1,000 行。

**掌機要一直登入我的帳號嗎？**
不用。轉檔是透過 SSH 在另一個一般帳號 `RenderLink` 下執行，你照常用自己的帳號玩遊戲。

## 參與貢獻

歡迎到 [Issues](https://github.com/lovemage/RenderLink/issues) 回報問題、提供硬體測試結果或送 pull request。請參考[安裝與疑難排解](docs/guide.md)和[建置說明](docs/build.md)。測試指令：`python -m unittest discover -s tests -v`。

⭐ 如果 RenderLink 幫你省下轉檔時間，按個星星能讓更多掌機和家用伺服器玩家找到它。

## 授權

[MIT](LICENSE)
