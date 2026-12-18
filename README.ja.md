![RenderLink](docs/assets/renderlink.png)

[English](README.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

# RenderLink

Windows PC と携帯型 PC で複数の動画を分担して変換します。RenderLink が両方の FFmpeg エンコーダーを試し、ファイル単位で割り当て、SSH で回収した MP4 を検証します。メイン PC だけでも使えます。

**[⬇ Windows x64 版をダウンロード](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip)** · [セットアップ](https://lovemage.github.io/RenderLink/#ja) · [SHA-256](https://github.com/lovemage/RenderLink/releases/latest) · [MIT](LICENSE)

> AI への依頼例「RenderLink で A.mov と B.mp4 の割り当てを確認して。携帯型 PC が使えれば分担して変換し、検証結果を教えてください。」

![動画の割り当て](docs/assets/routing.svg)

## 初回セットアップ

信頼できる LAN に Windows x64 の端末を接続します。メイン PC には OpenSSH クライアントと PATH 上の FFmpeg、ffprobe が必要です。FFmpeg はウィザードから WinGet で導入できます。未署名の ZIP には Python と MCP が含まれます。SHA-256 を照合し、両方の端末ですべて展開してください。

1. メイン PC で `renderlink.exe` をダブルクリックし、**1** を選びます。LAN の IPv4 を控え、必要なら PATH に追加します。ペアリングの確認画面を開いたままにします。
2. 携帯型 PC で `renderlink.exe` を管理者として起動し、**2** を選びます。メイン PC の IP と専用の標準ユーザー用パスワードを入力します。OpenSSH Server の導入、自動起動、接続元を絞ったファイアウォール規則の設定が行われます。指紋の表示を残します。
3. メイン PC に戻り、ペアリングを選び、携帯型 PC の IPv4 を入力します。**SHA-256 指紋全体**を照合します。新しい RenderLink パスワードを SSH に入力し、単体版 FFmpeg のコピーを許可します。携帯型 PC は普段のアカウントのまま使えます。
4. AI クライアントを選んで登録し、再起動します。後から **3** でも登録できます。PATH 変更後はサインインし直すか、展開先で `.\renderlink.exe` を使います。

```powershell
renderlink doctor
renderlink smoke --target worker --out check
renderlink plan A.mov B.mp4 --out exports
renderlink render A.mov B.mp4 --out exports
```

ファイル名を手元の動画に置き換えてください。`plan` は素材を送信せずに割り当てを表示し、`smoke` は音声付きの 10 秒のテスト映像を生成します。既存の出力や同名ファイルは上書きできません。

## 実行先を選ぶ

| `--target` | 動画の割り当て |
|---|---|
| `auto` | オフラインまたは空き RAM が 2 GiB 未満の端末を除外します。ハードウェアを優先し、同条件ならメイン PC から順番に振り分けます。 |
| `local` | メイン PC のみ。検出時にハードウェアが使えなければ CPU に切り替えます。SSH 接続は行いません。 |
| `cpu` | メイン PC の libx264。 |
| `gpu` | メイン PC の QSV、AMF、NVENC の順に選択。 |
| `worker` | ペアリングした携帯型 PC のみ。接続できない場合は失敗します。 |

各端末で別々の動画を並行処理します。1 本の動画は 1 台で処理し、RAM も個別に使用します。入力は信頼できる SDR の MP4、MOV、MKV、WebM。出力は 8 ビット H.264、目標 8 Mb/s、音声があれば最初のトラックを AAC にします。編集プロジェクト、字幕、HDR の維持には非対応です。

## Codex · Gemini CLI · Claude Code

**3** でインストール済みクライアントにローカル stdio MCP サーバーを登録できます。手動で登録する場合は該当するコマンドを実行し、必要に応じて実行ファイルの絶対パスを指定してください。

```powershell
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
claude mcp add --scope user renderlink -- renderlink mcp
```

`renderlink_doctor`、`renderlink_plan`、`renderlink_render` が使えます。後者 2 つは絶対パスの配列 `inputs`、`output_dir`、`target` を取ります。ローカルツールの使用を許可してください。`auto` と `worker` は動画全体を携帯型 PC に送る場合があります。外に出せない素材は `local` を指定します。

## スリープと再取得

実行中は画面の消灯を許可しながら Windows にスリープの抑止を要求します。待機中は携帯型 PC で **4** を選び、1～480 分を指定できます。電源接続を推奨します。手動スリープ、バッテリー設定、モダン スタンバイで SSH が切れることがあります。スリープ中は先に復帰させてください。

変換後の転送が中断したら `renderlink fetch JOB_ID` で再取得します。SHA-256 の照合と全編デコードが終わってから作業ファイルを削除します。変換自体の中断時は新しいジョブが必要です。`.renderlink` は公開しないでください。

<a id="manual"></a>

## SSH の手動設定

新規導入時は携帯型 PC の管理者 PowerShell で実行し、メイン PC の IPv4 を入力します。既存の SSH 設定がある場合は[ガイド](docs/guide.md)を先に確認してください。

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

メイン PC で実行し、`pair` の指紋を携帯型 PC と照合してから承認します。

```powershell
$worker = Read-Host 'Handheld IPv4'
Test-NetConnection $worker -Port 22
renderlink pair $worker
renderlink doctor
```

ソースから実行する場合は Python 3.10 以上で `renderlink` を `python renderlink.py` に置き換え、MCP 用に `requirements-mcp.txt` をインストールします。SSH には Windows Hello の PIN と別の専用パスワードを使います。

## 動作確認

Intel Arc B390 QSV、CPU libx264、ROG Xbox Ally X の Radeon 890M AMF を確認しました。携帯型 PC で 1080p30 のテスト映像 10 秒分の変換に 1.81 秒かかりました。転送と検証は含みません。Steam Deck は未検証、SteamOS は非対応です。

[Setup & troubleshooting](docs/guide.md) · [Test log](docs/validation.md) · [Codex skill](skills/renderlink/SKILL.md) · [Build](docs/build.md) · [Issues](https://github.com/lovemage/RenderLink/issues)
