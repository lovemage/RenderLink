<p align="center">
  <img src="docs/assets/renderlink.png" alt="RenderLink: Windows PC와 휴대용 게이밍 PC가 LAN으로 영상 인코딩을 나눠 처리">
</p>

<h3 align="center">놀고 있는 휴대용 PC나 남는 PC에 영상 인코딩을 맡기세요.</h3>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml"><img src="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/lovemage/RenderLink/releases/latest"><img src="https://img.shields.io/github/v/release/lovemage/RenderLink?color=ffa568" alt="Release"></a>
  <img src="https://img.shields.io/badge/Windows-x64-0078D4?logo=windows&logoColor=white" alt="Windows x64">
  <img src="https://img.shields.io/badge/MCP-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Gemini%20CLI-6E56CF" alt="MCP: Claude Code, Codex, Gemini CLI">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT"></a>
</p>

<p align="center">
  <b>CPU만 쓸 때보다 1.9배 빠름</b> · <b>작업 전체를 휴대용 PC에 맡기고 메인 PC는 자유롭게</b> · <b>AI 어시스턴트에게 한 문장이면 끝</b>
</p>

<p align="center">
  언어: <a href="README.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <b>한국어</b>
</p>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip"><b>⬇ Windows x64 다운로드</b></a> ·
  <a href="#빠른-시작">빠른 시작</a> · <a href="#벤치마크">벤치마크</a> · <a href="#작동-방식">작동 방식</a> ·
  <a href="#ai-어시스턴트에서-사용하기">AI 어시스턴트</a> · <a href="#자주-묻는-질문">FAQ</a>
</p>

---

PC 한 대로 여러 영상을 변환하면 한 편씩 차례를 기다려야 합니다. 그동안 옆에 있는 ROG Ally, 오래된 노트북, 두 번째 데스크톱의 하드웨어 인코더는 놀고 있습니다. RenderLink는 두 기기에서 FFmpeg 인코더를 직접 시험하고, SSH로 파일 단위 작업을 나눠 동시에 인코딩한 뒤, 모든 MP4를 검증하고 나서 폴더에 넣습니다. 클라우드 업로드도 계정도 필요 없고, 메인 PC 한 대로도 사용할 수 있습니다.

> AI에게 이렇게 요청해 보세요. “RenderLink로 A.mov와 B.mp4의 작업 배분을 확인해 줘. 휴대용 PC가 연결돼 있으면 두 기기로 나눠 변환하고 검증 결과를 알려 줘.”

## 여기서 시작하세요

| 가진 장비 | 바로 가기 |
|---|---|
| **Windows PC 한 대** | [빠른 시작](#빠른-시작)의 1단계와 5단계만. `--target local`은 SSH 없이 QSV, AMF, NVENC를 고릅니다. |
| **PC와 Windows 휴대용 PC 또는 남는 PC** | [빠른 시작](#빠른-시작): 한 번 페어링하면 이후 모든 작업에 두 대를 함께 씁니다. |
| **Claude Code, Codex, Gemini CLI** | [AI 어시스턴트에서 사용하기](#ai-어시스턴트에서-사용하기). |
| **ZIP 대신 uv로 설치** | [uv로 설치](#uv로-설치). |
| **먼저 결과를 보고 싶다면** | [벤치마크](#벤치마크). |

## 빠른 시작

두 기기 모두 Windows x64이며 신뢰할 수 있는 LAN에 연결합니다. 메인 PC에는 OpenSSH 클라이언트와 PATH에 등록된 FFmpeg, ffprobe가 필요합니다(마법사에서 WinGet으로 FFmpeg를 설치할 수 있습니다).

**1 · 다운로드.** [ZIP](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip)을 받고 [SHA-256](https://github.com/lovemage/RenderLink/releases/latest)을 확인한 뒤 두 기기에서 모두 압축을 풉니다. 서명되지 않은 ZIP이며 Python과 MCP가 포함되어 있습니다.

**2 · 메인 PC.** `renderlink.exe`를 두 번 클릭하고 **1**을 선택합니다. LAN IPv4를 확인하고 원하면 PATH에 추가합니다. 페어링 질문이 나오면 창을 그대로 두세요.

**3 · 휴대용 PC.** `renderlink.exe`를 관리자 권한으로 실행하고 **2**를 선택합니다. 메인 PC IP를 입력하고 전용 표준 사용자 암호를 두 번 입력합니다. 마법사가 OpenSSH Server를 설치하고, 자동 시작과 메인 PC에서만 접속할 수 있는 방화벽 규칙을 설정합니다. 지문이 표시된 창을 열어 두세요. 휴대용 PC에 RenderLink를 두지 않으려면 [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd)를 USB 메모리 등으로 휴대용 PC에 복사한 뒤 더블클릭하고 관리자 권한 확인에서 **예**를 누르세요. **2**번과 같은 질문을 하고 같은 단계를 실행합니다.

**4 · 페어링.** 메인 PC로 돌아와 페어링을 승인하고 휴대용 PC IPv4를 입력한 뒤 **SHA-256 지문 전체**를 비교합니다. SSH 프롬프트에 새 RenderLink 암호를 입력하고 독립 실행형 FFmpeg 복사를 승인합니다. 휴대용 PC는 원래 계정으로 계속 사용하세요. 이어서 등록할 AI 클라이언트를 고릅니다. 나중에 **3**을 선택해도 됩니다.

**5 · 인코딩.**

```powershell
renderlink doctor                                   # 기기별 사용 가능한 인코더 확인
renderlink smoke --target worker --out check        # 소리가 있는 10초 테스트 영상
renderlink plan   A.mov B.mp4 --out exports         # 배분 미리보기, 원본은 보내지 않음
renderlink render A.mov B.mp4 --out exports         # 인코딩, 회수, 검증
```

예시 파일명을 실제 영상 경로로 바꾸세요. 빈 출력 폴더나 서로 다른 파일명을 사용하세요. 기존 파일은 덮어쓰지 않습니다. PATH를 변경한 뒤에는 로그아웃했다가 다시 로그인하거나 압축을 푼 폴더에서 `.\renderlink.exe`를 실행하세요.

## 벤치마크

60초 1080p60 영상 4편(각 290 MB, 40 Mb/s H.264+AAC)을 H.264 8 Mb/s(`--quality share`)로 변환했습니다. LAN 전송, SHA-256 대조, 전체 디코딩 검증을 **포함한** 작업 전체의 실제 소요 시간입니다.

| 실행 위치 | `--target` | 소요 시간 | CPU만 사용 대비 |
|---|---|---:|---:|
| 메인 PC CPU (Core Ultra X7 358H, libx264) | `cpu` | 151초 | 1.0× |
| 휴대용 PC만 (ROG Xbox Ally X, Radeon 890M AMF) | `worker` | 141초 | 1.1× |
| 메인 PC GPU (Intel Arc B390 QSV) | `local` | 88초 | 1.7× |
| **두 대 자동 분배** (QSV+AMF) | `auto` | **80초** | **1.9×** |

결과가 의미하는 것:

- 메인 PC에 하드웨어 인코더가 없다면 휴대용 PC를 더하면 작업 시간이 거의 절반으로 줄어듭니다.
- 휴대용 PC 한 대만으로도 메인 PC의 CPU보다 빠르므로, `--target worker`로 맡겨 두면 그동안 메인 PC로 편집이나 게임을 할 수 있습니다.
- 메인 PC에 이미 빠른 GPU가 있다면 휴대용 PC가 더해 주는 몫은 약 10%입니다. 영상 한 편의 순수 QSV 인코딩은 9.2초이고 나머지 시간은 대부분 검증에 쓰이므로, 다음으로 빠르게 만들 부분은 검증입니다.

### 영상 한 편씩

한 번에 한 편만 변환한 결과입니다. 원본 형식과 측정 방법(명령 실행부터 검증된 결과물이 돌아올 때까지)은 같습니다.

| 영상 길이 | 메인 PC CPU | 메인 PC GPU (QSV) | 휴대용 PC만 |
|---|---:|---:|---:|
| 15초 | 10.2초 | 7.6초 | 24.9초 |
| 60초 | 35.2초 | 21.6초 | 44.8초 |
| 180초 | 104.1초 | 60.2초 | 97.2초 |

289 MB 업로드는 7.6초였으므로 네트워크는 병목이 아닙니다. 워커 작업마다 약 18초의 고정 비용(SSH 연결, 절전 방지 요청, 인코더 탐지, 검증)이 듭니다. 영상 한 편만 처리할 때 휴대용 PC가 CPU만 있는 메인 PC보다 빨라지는 것은 약 2분 이상부터이며, 하드웨어 인코더가 있는 PC보다는 빨라지지 않습니다. 짧은 영상 한 편은 메인 PC에서 처리하세요. 휴대용 PC는 여러 편을 한꺼번에 처리하거나 메인 PC를 비워 두고 싶을 때 유용합니다.

가정용 장비 한 세트에서 합성 테스트 영상으로 측정한 결과입니다. 실제 속도는 원본 코덱, 네트워크, 전원 설정에 따라 달라집니다. 같은 명령을 직접 가진 영상으로 실행해 비교해 보세요. 자세한 내용은 [테스트 기록](docs/validation.md)을 참고하세요.

## 작동 방식

![영상별 작업 배분](docs/assets/routing.svg)

| 단계 | 하는 일 |
|---|---|
| **탐지** | 기기마다 QSV, AMF, NVENC, libx264로 테스트 프레임 5장을 실제로 인코딩하고, 작동한 인코더만 사용합니다. 사용 가능한 RAM도 측정합니다. |
| **배분** | 하드웨어 우선, 조건이 같으면 메인 PC 우선입니다. 긴 파일부터, 그 시점에 총 길이가 가장 짧은 기기에 배정합니다. 오프라인이거나 RAM이 2 GiB 미만인 기기는 제외합니다. |
| **전송** | 파일 전체를 SSH로 페어링된 워커에 보냅니다. 호스트 키는 Ed25519로 고정되고, 로그인 키는 메인 PC 주소에서만 쓸 수 있습니다. |
| **인코딩** | 기기마다 큐 하나씩 동시에 실행합니다. 영상 한 편은 기기 한 대가 처리합니다. |
| **검증** | 돌아온 MP4가 SHA-256과 일치하고, H.264 영상과 예상한 오디오·길이를 갖추고, 끝까지 디코딩되는지 확인합니다. |
| **정리** | 메인 PC 쪽 파일 검증이 끝난 뒤에야 워커의 파일을 삭제합니다. |

**클라우드 없음, 덮어쓰기 없음, 관리자 계정 공유 없음. 내 파일이 검증되기 전에는 워커의 파일을 지우지 않습니다.**

### 인코더 선택

| `--target` | 영상별 작업 배분 |
|---|---|
| `auto` | 오프라인이거나 사용 가능한 RAM이 2 GiB 미만인 기기는 제외합니다. 하드웨어 인코더를 우선하고 조건이 같으면 메인 PC를 우선하며, 기기마다 총 길이가 비슷해지도록 배정합니다. |
| `local` | SSH 연결 없이 메인 PC에서 처리합니다. 하드웨어가 감지되지 않으면 CPU를 사용합니다. |
| `cpu` | 메인 PC의 libx264만 사용합니다. |
| `gpu` | 메인 PC의 QSV, AMF, NVENC 순서로 선택합니다. |
| `worker` | 페어링한 휴대용 PC만 사용합니다. 연결할 수 없으면 실패합니다. |

신뢰하는 SDR MP4, MOV, MKV, WebM을 입력하면 8비트 H.264로 출력합니다. 오디오가 있으면 첫 트랙을 AAC로 변환합니다. `--quality`로 레이트 컨트롤을 고릅니다.

| `--quality` | 레이트 컨트롤 |
|---|---|
| `share` | 8 Mb/s, 미리보기와 빠른 업로드용 |
| `high`(기본값) | 기기별 인코더의 고정 품질: libx264 CRF 18, QSV 20, AMF CQP 18/20/22, NVENC CQ 19 |
| `master` | 모든 기기에서 libx264 CRF 14 `slow`, 다시 편집할 파일용 |

### WebGL 장면 렌더링

`renderlink capture <bundle> shots.json --out <folder>`는 Three.js 장면 같은 정적 웹 페이지를 프레임 단위로 정확하게 영상으로 만듭니다. 휴대용 PC(`--target worker`, 기본값), 이 PC(`local`), 또는 두 기기 모두(`auto`)에서 실행할 수 있습니다. 프레임은 브라우저에서 바로 libx264(CRF 0–18)로 들어갑니다. 페이지 규격과 휴대용 PC가 기본값인 이유(테스트에서 이 PC의 브라우저 렌더링에 색이 틀어짐)는 [docs/capture.md](docs/capture.md)를 참고하세요.

### HyperFrames 프로젝트 렌더링

`renderlink hyperframes <프로젝트> -o out.mp4`는 HyperFrames 자체의 분산 렌더러로 프로젝트를 여러 구간으로 나누어 이 PC와 휴대용 PC가 함께 렌더링하고(기본값 `--target auto`), 이 PC에서 하나의 영상으로 합칩니다. 두 기기는 같은 Node, producer, 헤드리스 브라우저 빌드를 사용합니다(휴대용 PC에는 처음 사용할 때 자동으로 설치되며, 도구마다 최근에 사용한 2개 버전만 남깁니다). FFmpeg는 페어링 때 맞춘 빌드와 같아야 하며, 이 명령은 비교만 합니다. 각 구간은 소프트웨어 GL로 그리므로 두 기기의 화면이 거의 같습니다. 자세한 내용은 [docs/hyperframes.md](docs/hyperframes.md)를 참고하세요.

## AI 어시스턴트에서 사용하기

**3**을 선택하면 찾은 클라이언트에 로컬 stdio MCP 서버를 등록합니다. 직접 등록하려면:

```powershell
claude mcp add --scope user renderlink -- renderlink mcp
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
```

`renderlink`가 PATH에 없으면 실행 파일의 절대 경로를 지정하세요. `renderlink_doctor`, `renderlink_plan`, `renderlink_render`, `renderlink_capture`, `renderlink_hyperframes`를 사용할 수 있습니다. plan과 render는 절대 경로 목록 `inputs`, `output_dir`, `target`, `quality`를 받습니다. capture는 `bundle_dir`, `shots`, `output_dir`를 받으며 기본적으로 페이지 폴더를 휴대용 PC로 보냅니다. 클라이언트에 로컬 도구 사용을 허용하세요. `auto`와 `worker`는 원본 전체를 휴대용 PC로 전송할 수 있으므로, 외부로 보낼 수 없는 영상은 `local`을 선택하세요. [Codex skill](skills/renderlink/SKILL.md)도 함께 제공합니다.

## uv로 설치

ZIP을 내려받지 않으려면 [uv](https://docs.astral.sh/uv/)를 설치한 뒤 아래 명령을 실행하세요. `renderlink`가 PATH에 추가되며 Python과 MCP가 포함됩니다. 페어링 정보는 `%USERPROFILE%\.renderlink`에 저장됩니다. 휴대용 PC에서는 관리자 권한으로 `renderlink setup`을 실행하고 **2**를 선택하세요.

```powershell
uv tool install git+https://github.com/lovemage/RenderLink
renderlink setup
```

설치하지 않고 MCP 서버만 등록할 수도 있습니다:

```powershell
claude mcp add --scope user renderlink -- uvx --from git+https://github.com/lovemage/RenderLink renderlink mcp
```

소스에서 실행하려면 `renderlink`를 `python renderlink.py`(Python 3.10 이상)로 바꾸고 MCP용 `requirements-mcp.txt`를 설치하세요.

## 지원 하드웨어

| 하드웨어 | 인코더 | 상태 |
|---|---|---|
| Intel Arc B390 (Core Ultra X7 358H) | `h264_qsv` | 테스트 완료 |
| ROG Xbox Ally X (Radeon 890M) | `h264_amf` | 테스트 완료 |
| 모든 x64 CPU | `libx264` | 테스트 완료 |
| NVIDIA GeForce / RTX | `h264_nvenc` | 탐지만 확인, 실기 미검증 |
| 다른 Windows 10/11 x64 PC(워커) | 위 인코더 중 하나 | 작동할 것으로 예상, 제보 환영 |
| Windows를 설치한 Steam Deck | `h264_amf` | 미검증 |
| SteamOS, Linux, macOS | | 지원하지 않음 |

다른 기기에서 써 보셨나요? `renderlink doctor` 출력을 첨부해 [issue](https://github.com/lovemage/RenderLink/issues)를 열어 주시면 이 표에 추가하겠습니다.

## 절전 모드와 전송 재시도

작업 중에는 화면을 끌 수 있게 두고 Windows에 자동 절전 방지를 요청합니다. 작업 대기 중에는 휴대용 PC에서 **4**를 선택해 1~480분을 지정하세요. 전원 연결을 권장합니다. 수동 절전, 배터리 정책, 모던 스탠바이로 SSH가 끊길 수 있습니다. 이미 절전 모드라면 먼저 깨워 주세요.

인코딩 후 전송이 끊기면 `renderlink fetch JOB_ID`로 다시 받으세요. SHA-256 대조와 전체 디코딩이 끝난 뒤 원격 작업 파일을 삭제합니다. 인코딩 자체가 끊기면 새 작업이 필요합니다. `.renderlink`를 공개하지 마세요.

## 재시작한 뒤

작업과 작업 사이에 휴대용 PC에서 상주하는 RenderLink 프로그램은 없습니다. 매번 메인 PC가 SSH로 접속해 실행하므로 휴대용 PC에는 OpenSSH Server 서비스만 있으면 됩니다. 이 서비스는 부팅할 때 자동으로 시작되며 로그인할 필요가 없습니다.

- **SSH가 부팅 시 자동으로 시작되어야 합니다.** **2**번이 이렇게 설정합니다. 휴대용 PC의 SSH가 수동 시작으로 되어 있으면 `renderlink doctor`에 `warning`이 표시됩니다. 고치려면 휴대용 PC에서 관리자 권한으로 **2**번을 다시 실행하세요. 기존 계정과 방화벽 규칙은 그대로 유지됩니다. 또는 휴대용 PC에서 [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd)를 다시 더블클릭하세요(3단계 참고).
- **절전.** RenderLink는 절전 중인 휴대용 PC를 깨울 수 없습니다. **2**번의 “전원 연결 시 절전 안 함”에 **Y**로 답하거나 인코딩 전에 **4**번을 사용하세요. 배터리 사용 시 설정은 바꾸지 않습니다.
- **두 기기의 IP 주소를 고정하세요.** 페어링은 휴대용 PC의 주소에 묶이고, 휴대용 PC는 메인 PC 주소에서 온 키만 받습니다. 공유기의 DHCP 설정에서 두 주소를 예약하세요. 하나가 바뀌면 [가이드](docs/guide.md#an-existing-ssh-installation)를 참고하세요.
- **작업 도중 재시작**하면 그 인코딩은 중단됩니다. 휴대용 PC가 먼저 인코딩을 끝냈다면 `renderlink fetch JOB_ID`로 가져오고, 아니라면 작업을 다시 실행하세요.

<a id="manual"></a>

## SSH 수동 설정

<details>
<summary>2번 대신 휴대용 PC를 직접 설정하기</summary>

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

SSH에는 Windows Hello PIN과 별개인 전용 계정 암호가 필요합니다.

</details>

## 자주 묻는 질문

**영상이 내 네트워크 밖으로 나가나요?**
아니요. LAN 안에서 SSH로, 페어링한 워커에게만 전송됩니다. `--target local`, `cpu`, `gpu`는 SSH 연결을 전혀 하지 않습니다.

**긴 영상 한 편을 여러 기기로 나눠 처리할 수 있나요?**
아니요. 영상 한 편은 기기 한 대가 처리합니다. 두 번째 기기는 여러 파일을 처리할 때 도움이 됩니다.

**메인 PC에 이미 빠른 GPU가 있는데 쓸 만한가요?**
큐가 하나 더 생기거나(위 벤치마크에서 약 10%), `--target worker`로 작업 전체를 맡겨 메인 PC를 비워 둘 수 있습니다.

**어떤 형식과 설정을 지원하나요?**
입력: SDR MP4, MOV, MKV, WebM. 출력: H.264+AAC, `share`(8 Mb/s), `high`(고정 품질, 기본값), `master`(libx264 CRF 14) 중에서 고릅니다. HDR, 자막, HEVC/AV1은 아직 지원하지 않습니다.

**1분 정도의 쇼츠를 자주 만드는데 휴대용 PC에 맡겨야 하나요?**
한 편씩이라면 필요 없습니다. 60초 영상은 QSV가 있는 메인 PC에서 22초, 휴대용 PC에서는 전송을 포함해 45초가 걸립니다. 여러 편을 한꺼번에 맡기거나 메인 PC를 비워 두고 싶을 때 사용하세요. [영상 한 편씩](#영상-한-편씩)을 참고하세요.

**파일을 덮어쓰나요?**
절대 덮어쓰지 않습니다. 출력 이름이 이미 있으면 거부하며 원본도 수정하지 않습니다.

**ZIP이 서명되지 않았는데 안전한가요?**
릴리스 페이지의 SHA-256을 확인하거나, [uv](#uv로-설치)로 소스에서 설치해 먼저 코드를 읽어 보세요. 전체 약 1,000줄입니다.

**휴대용 PC는 내 계정으로 계속 써도 되나요?**
네. 인코딩은 SSH를 통해 별도의 표준 계정 `RenderLink`로 실행되므로 평소 계정으로 계속 게임을 하면 됩니다.

## 기여하기

버그 제보, 하드웨어 테스트 결과, 풀 리퀘스트는 [Issues](https://github.com/lovemage/RenderLink/issues)에서 환영합니다. [설정 및 문제 해결 가이드](docs/guide.md)와 [빌드 안내](docs/build.md)를 참고하세요. 테스트는 `python -m unittest discover -s tests -v`로 실행합니다.

⭐ RenderLink가 인코딩 시간을 줄여 줬다면 스타를 눌러 주세요. 더 많은 사람이 찾을 수 있습니다.

## 라이선스

[MIT](LICENSE)
