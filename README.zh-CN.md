<p align="center">
  <img src="docs/assets/renderlink.png" alt="RenderLink：Windows 主机和掌机通过局域网一起分担视频转码">
</p>

<h3 align="center">掌机和闲置电脑别放着，让它们帮你转码。</h3>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml"><img src="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/lovemage/RenderLink/releases/latest"><img src="https://img.shields.io/github/v/release/lovemage/RenderLink?color=ffa568" alt="Release"></a>
  <img src="https://img.shields.io/badge/Windows-x64-0078D4?logo=windows&logoColor=white" alt="Windows x64">
  <img src="https://img.shields.io/badge/MCP-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Gemini%20CLI-6E56CF" alt="MCP：Claude Code、Codex、Gemini CLI">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT"></a>
</p>

<p align="center">
  <b>比只用 CPU 快 1.9 倍</b> · <b>整批交给掌机，主机照常剪辑或玩游戏</b> · <b>对 AI 助手说一句话就能开始</b>
</p>

<p align="center">
  语言：<a href="README.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <b>简体中文</b> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip"><b>⬇ 下载 Windows x64 版</b></a> ·
  <a href="#快速开始">快速开始</a> · <a href="#实测数据">实测数据</a> · <a href="#工作原理">工作原理</a> ·
  <a href="#交给-ai-助手">AI 助手</a> · <a href="#常见问题">常见问题</a>
</p>

---

一批视频只在一台电脑上转，就只能一个接一个排队；旁边的 ROG Ally、旧笔记本或第二台台式机，硬件编码器却闲着没用。RenderLink 先在两台设备上实测 FFmpeg 编码器，通过 SSH 按文件分配任务、两边同时转码，每个 MP4 校验通过后才放进你的文件夹。不上传云端、无需注册账号，只有一台电脑也能用。

> 可以直接对 AI 说：“用 RenderLink 规划一下 A.mov 和 B.mp4 的转码。掌机在线就让两台分工，完成后告诉我校验结果。”

## 从这里开始

| 你的设备 | 看这里 |
|---|---|
| **只有一台 Windows 电脑** | [快速开始](#快速开始)的第 1 步和第 5 步。`--target local` 会自动选择 QSV、AMF 或 NVENC，不需要 SSH。 |
| **电脑＋Windows 掌机或闲置电脑** | [快速开始](#快速开始)：配对一次，之后每批视频都能两台一起转。 |
| **Claude Code、Codex 或 Gemini CLI** | [交给 AI 助手](#交给-ai-助手)。 |
| **想用 uv 安装，不下载 ZIP** | [用 uv 安装](#用-uv-安装)。 |
| **想先看效果** | [实测数据](#实测数据)。 |

## 快速开始

两台都是 Windows x64，连接在可信的局域网中。主机需要 OpenSSH 客户端，以及 PATH 中的 FFmpeg 和 ffprobe（向导可以通过 WinGet 安装 FFmpeg）。

**1 · 下载。** 下载 [ZIP](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip)，核对 [SHA-256](https://github.com/lovemage/RenderLink/releases/latest)，在两台设备上完整解压。ZIP 未签名，内含 Python 和 MCP。

**2 · 主机。** 双击 `renderlink.exe`，选择 **1**，记下局域网 IPv4。可以选择加入 PATH。停在配对提示处，先去设置掌机。

**3 · 掌机。** 以管理员身份运行 `renderlink.exe`，选择 **2**。输入主机 IP，为专用的标准账户设置两次密码。向导会安装 OpenSSH Server、设置开机启动，并添加只允许你的主机连接的防火墙规则。保留指纹画面。不想把 RenderLink 放到掌机的话，把 [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd) 复制到掌机（例如用 U 盘），双击后在管理员权限提示中点「是」。它会问同样的问题，执行和选项 **2** 相同的步骤。

**4 · 配对。** 回到主机同意配对，输入掌机 IPv4，逐字核对**完整的 SHA-256 指纹**。在 SSH 提示中输入新设置的 RenderLink 密码，同意复制独立版 FFmpeg。掌机平时照常用原来的账户登录。接着选择要注册的 AI 工具，之后也可以用选项 **3** 再注册。

**5 · 转码。**

```powershell
renderlink doctor                                   # 查看每台设备可用的编码器
renderlink smoke --target worker --out check        # 生成 10 秒带声音的测试画面
renderlink plan   A.mov B.mp4 --out exports         # 预览分配，不传输素材
renderlink render A.mov B.mp4 --out exports         # 转码、取回、校验
```

把示例文件名换成你自己的视频。请使用空的输出文件夹或不同的文件名，程序不会覆盖已有文件。PATH 更新后请注销再登录，或在解压目录中运行 `.\renderlink.exe`。

## 实测数据

4 个 60 秒的 1080p60 视频（每个 290 MB，40 Mb/s H.264＋AAC），转为 H.264 8 Mb/s（`--quality share`）。以下是整批完成的实际耗时，**已包含**局域网传输、SHA-256 核对和完整解码校验。

| 在哪里转 | `--target` | 整批耗时 | 对比只用 CPU |
|---|---|---:|---:|
| 主机 CPU（Core Ultra X7 358H，libx264） | `cpu` | 151 秒 | 1.0× |
| 只用掌机（ROG Xbox Ally X，Radeon 890M AMF） | `worker` | 141 秒 | 1.1× |
| 主机 GPU（Intel Arc B390 QSV） | `local` | 88 秒 | 1.7× |
| **两台自动分工**（QSV＋AMF） | `auto` | **80 秒** | **1.9×** |

这些数据说明：

- 主机没有硬件编码器时，加上掌机大约能把整批耗时减半。
- 只用掌机也比主机 CPU 快，所以 `--target worker` 可以把整批交给掌机，主机空出来剪辑或玩游戏。
- 主机已经有很快的 GPU 时，掌机还能再快约 10%。单个视频纯 QSV 编码只要 9.2 秒，其余时间大多花在校验上，所以校验是下一个要提速的地方。

### 单个视频

一次只转一个，素材格式相同，同样从执行命令算到成片校验完成、回到电脑：

| 时长 | 主机 CPU | 主机 GPU（QSV） | 只用掌机 |
|---|---:|---:|---:|
| 15 秒 | 10.2 秒 | 7.6 秒 | 24.9 秒 |
| 60 秒 | 35.2 秒 | 21.6 秒 | 44.8 秒 |
| 180 秒 | 104.1 秒 | 60.2 秒 | 97.2 秒 |

上传 289 MB 只用了 7.6 秒，网络不是瓶颈。掌机每个任务大约有 18 秒的固定开销（SSH 连接、防休眠请求、编码器检测和校验）。单个视频的话，时长大约 2 分钟以上，掌机才会比只有 CPU 的主机快；主机有硬件编码器时，单个视频都是主机更快。所以单个短视频留在主机转就行，掌机适合一次转一批，或者想让主机空出来的时候。

这是在一套家用设备上用合成测试视频跑出的结果，实际速度会因源编码、网络和电源设置而不同。可以用同样的命令拿自己的视频对比。详细记录见[测试记录](docs/validation.md)。

## 工作原理

![视频分配方式](docs/assets/routing.svg)

| 步骤 | 做了什么 |
|---|---|
| **检测** | 每台设备用 QSV、AMF、NVENC 和 libx264 实际编码 5 帧测试画面，只使用真正能跑的编码器，同时测量可用内存。 |
| **分配** | 硬件编码优先，同级优先本机。长的视频先分，每个交给当前累计总时长最少的设备。离线或可用内存少于 2 GiB 的设备会被跳过。 |
| **传输** | 整个文件通过 SSH 传给已配对的掌机。主机密钥固定为 Ed25519，登录密钥只允许你主机的 IP 使用。 |
| **转码** | 每台设备一个队列，同时进行。一个视频只由一台设备处理。 |
| **校验** | 取回的 MP4 必须与 SHA-256 一致，视频为 H.264，音频和时长正确，并且能从头到尾完整解码。 |
| **清理** | 主机上的成片校验通过后，才删除掌机上的工作文件。 |

**不上云、不覆盖文件、不共用管理员账户；你手里的成片校验通过前，掌机上的文件一个都不删。**

### 指定设备或自动分配

| `--target` | 视频分配方式 |
|---|---|
| `auto` | 跳过离线或可用内存少于 2 GiB 的设备。硬件编码优先，同级优先本机，让各设备分到的总时长差不多。 |
| `local` | 只用本机，不连接 SSH。优先使用硬件，检测不到时使用 CPU。 |
| `cpu` | 指定本机 CPU 的 libx264。 |
| `gpu` | 指定本机硬件编码，依次选择 QSV、AMF、NVENC。 |
| `worker` | 只交给已配对的掌机，连接不上就报错。 |

支持可信的 SDR MP4、MOV、MKV、WebM。输出 8 位 H.264，有音频时将第一条音轨转为 AAC。`--quality` 决定码率控制：

| `--quality` | 码率控制 |
|---|---|
| `share` | 8 Mb/s，适合预览和快速上传 |
| `high`（默认） | 各设备编码器使用恒定质量：libx264 CRF 18、QSV 20、AMF CQP 18/20/22、NVENC CQ 19 |
| `master` | 每台都用 libx264 CRF 14 `slow`，适合之后还要再剪辑的文件 |

### 渲染 WebGL 镜头

`renderlink capture <bundle> shots.json --out <folder>` 会把静态网页（例如 Three.js 场景）逐帧渲染成视频，可以在掌机（`--target worker`，默认）、这台电脑（`local`）或两台一起（`auto`）运行。画面直接从浏览器送进 libx264，CRF 0–18。网页需要遵循的格式，以及为什么默认交给掌机（测试时这台电脑的浏览器渲染出来会偏色），请看 [docs/capture.md](docs/capture.md)。

### 渲染 HyperFrames 项目

`renderlink hyperframes <项目文件夹> -o out.mp4` 使用 HyperFrames 自带的分布式渲染，把项目切成多段，由这台电脑和掌机一起计算（默认 `--target auto`），最后在这台电脑上合并成一个视频。两台使用相同版本的 Node、producer 和 headless 浏览器（掌机第一次使用时自动安装，每种工具只保留最近使用的 2 个版本）；FFmpeg 必须与这台电脑相同，配对时已经设置好，这个命令只做比对。每段都用软件绘图计算，两台算出的画面非常接近。详见 [docs/hyperframes.md](docs/hyperframes.md)。

## 交给 AI 助手

选项 **3** 会为检测到的客户端注册本地 stdio MCP 服务器。手动注册的命令如下：

```powershell
claude mcp add --scope user renderlink -- renderlink mcp
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
```

如果 `renderlink` 不在 PATH 中，请改用可执行文件的完整路径。AI 可以调用 `renderlink_doctor`、`renderlink_plan`、`renderlink_render`、`renderlink_capture`、`renderlink_hyperframes`。plan 和 render 接受 `inputs` 绝对路径列表、`output_dir`、`target` 和 `quality`。capture 接受 `bundle_dir`、`shots` 和 `output_dir`，默认把网页文件夹发送到掌机。请允许客户端使用本地工具。`auto` 和 `worker` 可能会把整个源文件传到已配对的掌机，素材需要留在主机上时请选 `local`。另附 [Codex skill](skills/renderlink/SKILL.md)。

## 用 uv 安装

不想下载 ZIP 的话，装好 [uv](https://docs.astral.sh/uv/) 后运行下面的命令，`renderlink` 会加入 PATH，并内含 Python 和 MCP。配对数据保存在 `%USERPROFILE%\.renderlink`。在掌机上以管理员身份运行 `renderlink setup` 并选择 **2**。

```powershell
uv tool install git+https://github.com/lovemage/RenderLink
renderlink setup
```

也可以不安装，直接注册 MCP 服务器：

```powershell
claude mcp add --scope user renderlink -- uvx --from git+https://github.com/lovemage/RenderLink renderlink mcp
```

从源代码运行时，把 `renderlink` 换成 `python renderlink.py`（Python 3.10 及以上），MCP 需另外安装 `requirements-mcp.txt`。

## 支持的硬件

| 硬件 | 编码器 | 状态 |
|---|---|---|
| Intel Arc B390（Core Ultra X7 358H） | `h264_qsv` | 已实测 |
| ROG Xbox Ally X（Radeon 890M） | `h264_amf` | 已实测 |
| 任意 x64 CPU | `libx264` | 已实测 |
| NVIDIA GeForce / RTX | `h264_nvenc` | 可检测，尚未真机测试 |
| 其他 Windows 10/11 x64 电脑作为 worker | 以上任意一种 | 理论上可用，欢迎反馈 |
| 安装 Windows 的 Steam Deck | `h264_amf` | 尚未测试 |
| SteamOS、Linux、macOS | | 不支持 |

在其他设备上试过了吗？欢迎[提 issue](https://github.com/lovemage/RenderLink/issues) 并附上 `renderlink doctor` 的输出，我们会把它加进这张表。

## 关屏、休眠与中断重试

执行任务时，程序会请求 Windows 保持工作中的设备唤醒，屏幕仍可关闭。等待派活时可以在掌机上选 **4**，设置 1 到 480 分钟。建议接通电源。手动休眠、电池策略或 Modern Standby 仍可能中断 SSH，已经休眠的设备要先唤醒。

掌机已经编码完成但回传中断时，运行 `renderlink fetch JOB_ID`。主机核对 SHA-256 并完整解码后才会清理远程工作文件。编码过程中断则需要新建任务。请勿公开 `.renderlink`。

## 重启之后

两次任务之间，掌机上不会常驻任何 RenderLink 程序。每批视频都是主机通过 SSH 连进来执行的，所以掌机只需要 OpenSSH Server 服务；这个服务开机就会启动，不需要有人登录。

- **SSH 要设为开机自动启动。** 选项 **2** 会帮你设置。如果掌机的 SSH 是手动启动，`renderlink doctor` 会显示 `warning`。要修复的话，在掌机上以管理员身份重新运行选项 **2**，现有账户和防火墙规则都会保留。也可以在掌机上再双击一次 [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd)（见第 3 步）。
- **休眠。** RenderLink 无法唤醒已经休眠的掌机。在选项 **2** 中对“接通电源时永不休眠”回答 **Y**，或者在转码前使用选项 **4**。电池模式下的设置不会被修改。
- **两台设备的 IP 要固定。** 配对绑定掌机的 IP，掌机也只接受来自主机 IP 的密钥。请在路由器的 DHCP 设置中保留这两个地址。如果其中一个变了，请参考[操作指南](docs/guide.md#an-existing-ssh-installation)。
- **转码过程中重启**会中断这个视频。如果掌机已经先编码完成，用 `renderlink fetch JOB_ID` 取回；没有完成就重新运行一次任务。

<a id="manual"></a>

## 手动配置 SSH

<details>
<summary>不用选项 2，改为手动设置掌机</summary>

以下适用于全新安装。在掌机的管理员 PowerShell 中输入主机 IPv4。如果已有 SSH 账户或防火墙规则，请先阅读[操作指南](docs/guide.md)，避免影响现有连接。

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

在主机上运行以下命令，确认 `pair` 显示的指纹与掌机一致后再接受。

```powershell
$worker = Read-Host 'Handheld IPv4'
Test-NetConnection $worker -Port 22
renderlink pair $worker
renderlink doctor
```

SSH 使用专用账户的密码，Windows Hello PIN 只用于设备登录。

</details>

## 常见问题

**视频会离开我的网络吗？**
不会。视频只会通过局域网 SSH 传给你配对的那台掌机。`--target local`、`cpu`、`gpu` 完全不会建立 SSH 连接。

**一个很长的视频能拆给两台一起转吗？**
不能。一个视频由一台设备处理，多个视频的批量任务才会用到第二台。

**我的主机已经有很快的 GPU，还值得用吗？**
可以多一个队列（上面的实测快约 10%），或者用 `--target worker` 把整批交给掌机，主机空出来做别的事。

**支持哪些格式和设置？**
输入：SDR 的 MP4、MOV、MKV、WebM。输出：H.264＋AAC，可选 `share`（8 Mb/s）、`high`（恒定质量，默认）或 `master`（libx264 CRF 14）。目前还不支持 HDR、字幕和 HEVC/AV1。

**我经常剪一分钟左右的短视频，要交给掌机吗？**
一次一个的话不用。60 秒的视频在有 QSV 的主机上 22 秒完成，交给掌机加上传输要 45 秒。一次丢一批，或者想让主机空出来时再交给掌机。详见[单个视频](#单个视频)。

**会覆盖我的文件吗？**
绝对不会。输出文件名已存在时会直接拒绝，源文件也不会被修改。

**ZIP 没有签名，安全吗？**
可以核对发布页上的 SHA-256，或者用 [uv](#用-uv-安装) 从源代码安装，先读一遍代码。整个项目大约 1,000 行。

**掌机要一直登录我的账户吗？**
不用。转码是通过 SSH 在另一个标准账户 `RenderLink` 下运行的，你照常用自己的账户玩游戏。

## 参与贡献

欢迎在 [Issues](https://github.com/lovemage/RenderLink/issues) 反馈问题、提供硬件测试结果或提交 pull request。请参考[安装与故障排查](docs/guide.md)和[构建说明](docs/build.md)。测试命令：`python -m unittest discover -s tests -v`。

⭐ 如果 RenderLink 帮你省下了转码时间，点个 Star 能让更多掌机和家用服务器玩家找到它。

## 许可证

[MIT](LICENSE)
