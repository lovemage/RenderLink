![RenderLink](docs/assets/renderlink.png)

[English](README.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

# RenderLink

Windows PC와 휴대용 PC에 여러 영상의 인코딩 작업을 나눠 맡길 수 있습니다. RenderLink가 각 기기에서 FFmpeg 인코더를 시험한 뒤 파일 단위로 배정합니다. 완성된 MP4는 SSH로 가져와 검증합니다. 메인 PC 한 대로도 사용할 수 있습니다.

**[⬇ Windows x64 다운로드](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip)** · [설치 안내](https://lovemage.github.io/RenderLink/#ko) · [SHA-256](https://github.com/lovemage/RenderLink/releases/latest) · [MIT](LICENSE)

> AI에게 이렇게 요청해 보세요. “RenderLink로 A.mov와 B.mp4의 작업 배분을 확인해 줘. 휴대용 PC가 연결돼 있으면 두 기기로 나눠 변환하고 검증 결과를 알려 줘.”

![영상별 작업 배분](docs/assets/routing.svg)

## 처음 설정하기

신뢰할 수 있는 LAN에 Windows x64 기기를 연결하세요. 메인 PC에는 OpenSSH 클라이언트와 PATH에 등록된 FFmpeg, ffprobe가 필요합니다. 마법사에서 WinGet으로 FFmpeg를 설치할 수 있습니다. Python과 MCP를 포함한 ZIP은 서명되지 않았습니다. SHA-256을 확인하고 두 기기에서 파일을 모두 풀어 주세요.

1. 메인 PC에서 `renderlink.exe`를 두 번 클릭하고 **1**을 선택합니다. LAN IPv4를 확인하고 원하면 PATH에 추가합니다. 페어링 질문이 나오면 창을 그대로 두세요.
2. 휴대용 PC에서 `renderlink.exe`를 관리자 권한으로 실행하고 **2**를 선택합니다. 메인 PC IP를 입력하고 전용 표준 사용자 암호를 두 번 입력합니다. 마법사가 OpenSSH Server를 설치하고 자동 시작과 접속 IP 제한 방화벽 규칙을 설정합니다. 지문이 표시된 창을 열어 두세요.
3. 메인 PC로 돌아와 페어링을 선택하고 휴대용 PC IPv4를 입력합니다. **SHA-256 지문 전체**가 일치하는지 확인하세요. SSH 창에 새 RenderLink 암호를 입력하고 독립 실행형 FFmpeg 복사를 승인합니다. 휴대용 PC는 원래 계정으로 계속 사용하세요.
4. AI 클라이언트를 등록하고 다시 시작합니다. 나중에 **3**을 선택해도 됩니다. PATH를 변경한 뒤에는 로그아웃했다가 다시 로그인하거나 압축을 푼 폴더에서 `.\renderlink.exe`를 실행하세요.

```powershell
renderlink doctor
renderlink smoke --target worker --out check
renderlink plan A.mov B.mp4 --out exports
renderlink render A.mov B.mp4 --out exports
```

예시 파일명을 실제 영상 경로로 바꾸세요. `plan`은 원본을 보내지 않고 배분만 보여 줍니다. `smoke`는 소리가 있는 10초 테스트 영상을 만듭니다. 기존 파일을 덮어쓰지 않으므로 서로 다른 이름과 빈 출력 폴더를 사용하세요.

## 인코더 선택

| `--target` | 영상별 작업 배분 |
|---|---|
| `auto` | 오프라인이거나 사용 가능한 RAM이 2 GiB 미만인 기기는 제외합니다. 하드웨어 인코더를 우선하고 조건이 같으면 메인 PC부터 번갈아 배정합니다. |
| `local` | SSH 연결 없이 메인 PC에서 처리합니다. 하드웨어가 감지되지 않으면 CPU를 사용합니다. |
| `cpu` | 메인 PC의 libx264만 사용합니다. |
| `gpu` | 메인 PC의 QSV, AMF, NVENC 순서로 선택합니다. |
| `worker` | 페어링한 휴대용 PC만 사용합니다. 연결할 수 없으면 실패합니다. |

두 기기는 서로 다른 영상을 동시에 처리합니다. 영상 한 편은 기기 한 대가 담당하며 RAM도 따로 사용합니다. 신뢰하는 SDR MP4, MOV, MKV, WebM을 입력하면 8비트 H.264, 목표 8 Mb/s로 출력합니다. 오디오가 있으면 첫 트랙을 AAC로 변환합니다. 편집 프로젝트 렌더링, 자막 및 HDR 보존은 지원하지 않습니다.

## Codex · Gemini CLI · Claude Code

**3**을 선택하면 설치된 클라이언트에 로컬 stdio MCP 서버를 등록합니다. 수동으로 설정할 때는 해당 클라이언트의 명령만 실행하세요. 필요하면 실행 파일의 절대 경로를 지정하세요.

```powershell
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
claude mcp add --scope user renderlink -- renderlink mcp
```

`renderlink_doctor`, `renderlink_plan`, `renderlink_render`를 사용할 수 있습니다. 뒤의 두 도구는 절대 경로 목록 `inputs`, `output_dir`, `target`을 받습니다. 클라이언트에 로컬 도구 사용을 허용하세요. `auto`와 `worker`는 원본 전체를 휴대용 PC로 전송할 수 있습니다. 외부로 보낼 수 없는 영상은 `local`을 선택하세요.

## 절전 모드와 전송 재시도

작업 중에는 화면을 끌 수 있게 두고 Windows에 자동 절전 방지를 요청합니다. 작업 대기 중에는 휴대용 PC에서 **4**를 선택해 1~480분을 지정하세요. 전원 연결을 권장합니다. 수동 절전, 배터리 정책, 모던 스탠바이로 SSH가 끊길 수 있습니다. 이미 절전 모드라면 먼저 깨워 주세요.

인코딩 후 전송이 끊기면 `renderlink fetch JOB_ID`로 다시 받으세요. SHA-256 대조와 전체 디코딩이 끝난 뒤 원격 작업 파일을 삭제합니다. 인코딩 자체가 끊기면 새 작업이 필요합니다. `.renderlink`를 공개하지 마세요.

<a id="manual"></a>

## SSH 수동 설정

새로 설치하는 휴대용 PC에서 관리자 PowerShell로 실행하고 메인 PC IPv4를 입력하세요. 기존 SSH 계정이나 방화벽 규칙이 있다면 [가이드](docs/guide.md)를 먼저 읽으세요.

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

메인 PC에서 다음 명령을 실행합니다. `pair`가 표시한 지문을 휴대용 PC의 지문과 비교하고 일치할 때만 승인하세요.

```powershell
$worker = Read-Host 'Handheld IPv4'
Test-NetConnection $worker -Port 22
renderlink pair $worker
renderlink doctor
```

소스에서 실행하려면 Python 3.10 이상에서 `renderlink`를 `python renderlink.py`로 바꾸고 MCP용 `requirements-mcp.txt`를 설치하세요. SSH에는 Windows Hello PIN과 별개인 전용 계정 암호가 필요합니다.

## 실제 테스트

Intel Arc B390 QSV, CPU libx264, ROG Xbox Ally X의 Radeon 890M AMF를 검증했습니다. 휴대용 PC에서 1080p30 테스트 영상 10초 분량을 인코딩하는 데 1.81초가 걸렸습니다. 전송 및 검증 시간은 제외했습니다. Steam Deck은 아직 테스트하지 않았고 SteamOS는 지원하지 않습니다.

[Setup & troubleshooting](docs/guide.md) · [Test log](docs/validation.md) · [Codex skill](skills/renderlink/SKILL.md) · [Build](docs/build.md) · [Issues](https://github.com/lovemage/RenderLink/issues)
