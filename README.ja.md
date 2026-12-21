<p align="center">
  <img src="docs/assets/renderlink.png" alt="RenderLink：Windows PC と携帯型ゲーミング PC が LAN で動画のエンコードを分担">
</p>

<h3 align="center">使っていない携帯型 PC や予備の PC に、動画のエンコードを任せましょう。</h3>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml"><img src="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/lovemage/RenderLink/releases/latest"><img src="https://img.shields.io/github/v/release/lovemage/RenderLink?color=ffa568" alt="Release"></a>
  <img src="https://img.shields.io/badge/Windows-x64-0078D4?logo=windows&logoColor=white" alt="Windows x64">
  <img src="https://img.shields.io/badge/MCP-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Gemini%20CLI-6E56CF" alt="MCP：Claude Code、Codex、Gemini CLI">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT"></a>
</p>

<p align="center">
  <b>CPU だけの場合より 1.9 倍速い</b> · <b>まとめて携帯型 PC に任せれば、メイン PC は空いたまま</b> · <b>AI アシスタントに一言頼むだけ</b>
</p>

<p align="center">
  言語：<a href="README.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.zh-CN.md">简体中文</a> · <b>日本語</b> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip"><b>⬇ Windows x64 版をダウンロード</b></a> ·
  <a href="#クイックスタート">クイックスタート</a> · <a href="#ベンチマーク">ベンチマーク</a> · <a href="#仕組み">仕組み</a> ·
  <a href="#ai-アシスタントから使う">AI アシスタント</a> · <a href="#よくある質問">よくある質問</a>
</p>

---

1 台の PC で複数の動画を変換すると、1 本ずつ順番待ちになります。その横にある ROG Ally や古いノート PC、2 台目のデスクトップのハードウェアエンコーダーは使われないままです。RenderLink は両方のマシンで FFmpeg エンコーダーを実際に試し、SSH でファイル単位に割り当てて同時に変換し、すべての MP4 を検証してからフォルダーに置きます。クラウドへのアップロードもアカウント登録も不要で、メイン PC 1 台でも使えます。

> AI への依頼例：「RenderLink で A.mov と B.mp4 の割り当てを確認して。携帯型 PC が使えれば分担して変換し、検証結果を教えてください。」

## まずはここから

| お使いの環境 | 参照先 |
|---|---|
| **Windows PC 1 台** | [クイックスタート](#クイックスタート)の手順 1 と 5 のみ。`--target local` で QSV、AMF、NVENC を SSH なしで使います。 |
| **PC と Windows の携帯型 PC または予備の PC** | [クイックスタート](#クイックスタート)：一度ペアリングすれば、以降は毎回 2 台で分担できます。 |
| **Claude Code、Codex、Gemini CLI** | [AI アシスタントから使う](#ai-アシスタントから使う)。 |
| **ZIP ではなく uv で入れたい** | [uv でインストール](#uv-でインストール)。 |
| **まず効果を見たい** | [ベンチマーク](#ベンチマーク)。 |

## クイックスタート

どちらも Windows x64 で、信頼できる LAN に接続します。メイン PC には OpenSSH クライアントと、PATH 上の FFmpeg と ffprobe が必要です（FFmpeg はウィザードから WinGet で導入できます）。

**1 · ダウンロード。** [ZIP](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip) を入手して [SHA-256](https://github.com/lovemage/RenderLink/releases/latest) を照合し、両方のマシンですべて展開します。ZIP は未署名で、Python と MCP が含まれます。

**2 · メイン PC。** `renderlink.exe` をダブルクリックし、**1** を選びます。LAN の IPv4 を控え、必要なら PATH に追加します。ペアリングの確認画面は開いたままにします。

**3 · 携帯型 PC。** `renderlink.exe` を管理者として起動し、**2** を選びます。メイン PC の IP と、専用の標準ユーザー用パスワードを 2 回入力します。OpenSSH Server の導入、自動起動、メイン PC からの接続だけを許可するファイアウォール規則の設定が行われます。指紋の表示を残しておきます。携帯型 PC に RenderLink を置かない場合は、[`setup/handheld-setup.cmd`](setup/handheld-setup.cmd) を USB メモリなどで携帯型 PC にコピーし、ダブルクリックして管理者権限の確認で「はい」を選びます。**2** と同じ質問をして、同じ手順を実行します。

**4 · ペアリング。** メイン PC に戻ってペアリングを承認し、携帯型 PC の IPv4 を入力して **SHA-256 指紋全体**を照合します。SSH のプロンプトに新しい RenderLink パスワードを入力し、単体版 FFmpeg のコピーを許可します。携帯型 PC は普段のアカウントのまま使えます。続けて登録する AI クライアントを選びます。後から **3** でも登録できます。

**5 · 変換。**

```powershell
renderlink doctor                                   # 各マシンで使えるエンコーダーを確認
renderlink smoke --target worker --out check        # 音声付き 10 秒のテスト映像
renderlink plan   A.mov B.mp4 --out exports         # 割り当てを確認（素材は送信しない）
renderlink render A.mov B.mp4 --out exports         # 変換・回収・検証
```

ファイル名を手元の動画に置き換えてください。空の出力フォルダーか別のファイル名を使います。既存のファイルは上書きされません。PATH 変更後はサインインし直すか、展開先で `.\renderlink.exe` を実行します。

## ベンチマーク

60 秒の 1080p60 動画 4 本（各 290 MB、40 Mb/s H.264＋AAC）を H.264 8 Mb/s（`--quality share`）に変換。LAN 転送、SHA-256 照合、全編デコードによる検証を**含めた**、バッチ全体の実時間です。

| 実行先 | `--target` | 所要時間 | CPU のみとの比較 |
|---|---|---:|---:|
| メイン PC の CPU（Core Ultra X7 358H、libx264） | `cpu` | 151 秒 | 1.0× |
| 携帯型 PC のみ（ROG Xbox Ally X、Radeon 890M AMF） | `worker` | 141 秒 | 1.1× |
| メイン PC の GPU（Intel Arc B390 QSV） | `local` | 88 秒 | 1.7× |
| **2 台で自動分担**（QSV＋AMF） | `auto` | **80 秒** | **1.9×** |

この結果からわかること：

- メイン PC にハードウェアエンコーダーがなければ、携帯型 PC を加えるとバッチ時間はほぼ半分になります。
- 携帯型 PC 単体でもメイン PC の CPU より速いので、`--target worker` で任せている間、メイン PC は編集やゲームに使えます。
- メイン PC に高速な GPU がある場合、携帯型 PC の上乗せは約 10% です。1 本あたりの QSV エンコード自体は 9.2 秒で、残りの大半は検証にかかっています。次に高速化するのは検証です。

### 単体の動画

1 本ずつ変換した場合です。素材の形式も、計測方法（コマンド実行から検証済みのファイルが戻るまで）も同じです。

| 動画の長さ | メイン PC の CPU | メイン PC の GPU（QSV） | 携帯型 PC のみ |
|---|---:|---:|---:|
| 15 秒 | 10.2 秒 | 7.6 秒 | 24.9 秒 |
| 60 秒 | 35.2 秒 | 21.6 秒 | 44.8 秒 |
| 180 秒 | 104.1 秒 | 60.2 秒 | 97.2 秒 |

289 MB のアップロードは 7.6 秒で、ネットワークはボトルネックではありません。ワーカーのジョブには 1 件あたり約 18 秒の固定コスト（SSH 接続、スリープ抑止の要求、エンコーダーの検出、検証）がかかります。単体の動画では、CPU のみのメイン PC を携帯型 PC が上回るのはおよそ 2 分以上の動画からで、ハードウェアエンコーダーのある PC は上回りません。短い動画を 1 本だけ変換するならメイン PC で十分です。携帯型 PC が役立つのは、まとめて変換するときや、メイン PC を空けておきたいときです。

1 組の家庭用環境で、合成テスト映像を使って測定した結果です。実際の速度は素材のコーデック、ネットワーク、電源設定によって変わります。同じコマンドを手元の動画で実行して比較できます。詳しくは[テストログ](docs/validation.md)を参照してください。

## 仕組み

![動画の割り当て](docs/assets/routing.svg)

| 手順 | 内容 |
|---|---|
| **検出** | 各マシンで QSV、AMF、NVENC、libx264 を使って 5 フレームを実際にエンコードし、動作したエンコーダーだけを使います。空き RAM も測定します。 |
| **割り当て** | ハードウェア優先、同条件ならメイン PC。長いファイルから順に、その時点で合計時間が最も短いマシンに割り当てます。オフラインや空き RAM 2 GiB 未満のマシンは除外します。 |
| **転送** | ファイル全体を SSH でペアリング済みのワーカーに送ります。ホスト鍵は Ed25519 で固定し、ログイン鍵はメイン PC のアドレスからのみ使えます。 |
| **変換** | マシンごとに 1 つのキューを同時に実行します。1 本の動画は 1 台で処理します。 |
| **検証** | 戻ってきた MP4 が SHA-256 と一致し、H.264 の映像、想定どおりの音声と長さを持ち、最後までデコードできることを確認します。 |
| **後片付け** | メイン PC 側のファイルの検証が通ってから、ワーカー側のファイルを削除します。 |

**クラウドなし、上書きなし、管理者アカウントの共有なし。手元のファイルの検証が終わるまで、ワーカー側のファイルは削除しません。**

### 実行先を選ぶ

| `--target` | 動画の割り当て |
|---|---|
| `auto` | オフラインまたは空き RAM が 2 GiB 未満の端末を除外します。ハードウェアを優先し、同条件ならメイン PC。各マシンの合計時間がそろうように振り分けます。 |
| `local` | メイン PC のみ。検出時にハードウェアが使えなければ CPU に切り替えます。SSH 接続は行いません。 |
| `cpu` | メイン PC の libx264。 |
| `gpu` | メイン PC の QSV、AMF、NVENC の順に選択。 |
| `worker` | ペアリングした携帯型 PC のみ。接続できない場合は失敗します。 |

入力は信頼できる SDR の MP4、MOV、MKV、WebM。出力は 8 ビット H.264、音声があれば最初のトラックを AAC にします。レート制御は `--quality` で選びます。

| `--quality` | レート制御 |
|---|---|
| `share` | 8 Mb/s。プレビューや手早いアップロード向け |
| `high`（既定） | 各マシンのエンコーダーで固定品質：libx264 CRF 18、QSV 20、AMF CQP 18/20/22、NVENC CQ 19 |
| `master` | すべてのマシンで libx264 CRF 14 `slow`。あとで再編集するファイル向け |

### WebGL ショットのレンダリング

`renderlink capture <bundle> shots.json --out <folder>` は、Three.js シーンなどの静的な Web ページをフレーム単位で正確に動画にします。携帯型 PC（`--target worker`、既定）、この PC（`local`）、両方（`auto`）で実行できます。フレームはブラウザーから直接 libx264（CRF 0–18）に送られます。ページの仕様と、携帯型 PC が既定である理由（テストではこの PC のブラウザーの描画に色かぶりが出た）は [docs/capture.md](docs/capture.md) を参照してください。

### HyperFrames プロジェクトをレンダリング

`renderlink hyperframes <プロジェクト> -o out.mp4` は HyperFrames 自体の分散レンダラーでプロジェクトをチャンクに分け、この PC と携帯型 PC で同時にレンダリングし（既定は `--target auto`）、この PC で 1 本の動画に結合します。両方のマシンで同じ Node、producer、ヘッドレスブラウザーのビルドを使います（携帯型 PC には初回に自動でインストールされ、各ツールは直近に使った 2 バージョンだけを残します）。FFmpeg はペアリング時に揃えたものと一致している必要があり、このコマンドは比較のみ行います。チャンクはソフトウェア GL で描画するため、2 台の画面はほぼ一致します。詳しくは [docs/hyperframes.md](docs/hyperframes.md) を参照してください。

## AI アシスタントから使う

**3** で、見つかったクライアントにローカル stdio MCP サーバーを登録します。手動で登録する場合：

```powershell
claude mcp add --scope user renderlink -- renderlink mcp
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
```

`renderlink` が PATH にない場合は実行ファイルの絶対パスを指定します。`renderlink_doctor`、`renderlink_plan`、`renderlink_render`、`renderlink_capture`、`renderlink_hyperframes` が使えます。plan と render は絶対パスの配列 `inputs`、`output_dir`、`target`、`quality` を取ります。capture は `bundle_dir`、`shots`、`output_dir` を取り、既定ではページ一式を携帯型 PC に送ります。ローカルツールの使用を許可してください。`auto` と `worker` は動画全体を携帯型 PC に送る場合があります。外に出せない素材は `local` を指定します。[Codex skill](skills/renderlink/SKILL.md) も同梱しています。

## uv でインストール

ZIP をダウンロードしたくない場合は、[uv](https://docs.astral.sh/uv/) を入れたうえで次を実行します。`renderlink` が PATH に追加され、Python と MCP も含まれます。ペアリング情報は `%USERPROFILE%\.renderlink` に保存されます。携帯型 PC では管理者として `renderlink setup` を実行し、**2** を選びます。

```powershell
uv tool install git+https://github.com/lovemage/RenderLink
renderlink setup
```

インストールせずに MCP サーバーだけ登録することもできます：

```powershell
claude mcp add --scope user renderlink -- uvx --from git+https://github.com/lovemage/RenderLink renderlink mcp
```

ソースから実行する場合は、`renderlink` を `python renderlink.py`（Python 3.10 以上）に置き換え、MCP 用に `requirements-mcp.txt` をインストールします。

## 対応ハードウェア

| ハードウェア | エンコーダー | 状況 |
|---|---|---|
| Intel Arc B390（Core Ultra X7 358H） | `h264_qsv` | 動作確認済み |
| ROG Xbox Ally X（Radeon 890M） | `h264_amf` | 動作確認済み |
| x64 CPU 全般 | `libx264` | 動作確認済み |
| NVIDIA GeForce / RTX | `h264_nvenc` | 検出のみ、実機未検証 |
| その他の Windows 10/11 x64 PC（ワーカー） | 上記いずれか | 動作する見込み、報告歓迎 |
| Windows を入れた Steam Deck | `h264_amf` | 未検証 |
| SteamOS、Linux、macOS | | 非対応 |

ほかの機器で試しましたか？`renderlink doctor` の出力を添えて [issue](https://github.com/lovemage/RenderLink/issues) を開いていただければ、この表に追加します。

## スリープと再取得

実行中は画面の消灯を許可しながら Windows にスリープの抑止を要求します。待機中は携帯型 PC で **4** を選び、1～480 分を指定できます。電源接続を推奨します。手動スリープ、バッテリー設定、モダン スタンバイで SSH が切れることがあります。スリープ中は先に復帰させてください。

変換後の転送が中断したら `renderlink fetch JOB_ID` で再取得します。SHA-256 の照合と全編デコードが終わってから作業ファイルを削除します。変換自体の中断時は新しいジョブが必要です。`.renderlink` は公開しないでください。

## 再起動したら

ジョブとジョブの間、携帯型 PC で RenderLink のプログラムが常駐することはありません。毎回メイン PC が SSH で接続して実行するので、携帯型 PC に必要なのは OpenSSH Server サービスだけです。このサービスは起動時に自動で始まり、サインインは不要です。

- **SSH を起動時に自動で開始する。** **2** で設定されます。携帯型 PC の SSH が手動開始になっていると、`renderlink doctor` に `warning` が表示されます。直すには、携帯型 PC で管理者として **2** をもう一度実行します。既存のアカウントとファイアウォール規則はそのまま残ります。または携帯型 PC で [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd) をもう一度ダブルクリックします（手順 3 を参照）。
- **スリープ。** RenderLink はスリープ中の携帯型 PC を起こせません。**2** の「電源接続時はスリープしない」に **Y** と答えるか、変換の前に **4** を使ってください。バッテリー駆動時の設定は変更しません。
- **両方の IP アドレスを固定する。** ペアリングは携帯型 PC のアドレスに結び付き、携帯型 PC はメイン PC のアドレスからの鍵だけを受け付けます。ルーターの DHCP 設定で両方のアドレスを予約してください。どちらかが変わった場合は[ガイド](docs/guide.md#an-existing-ssh-installation)を参照してください。
- **ジョブの途中で再起動**すると、その変換は止まります。携帯型 PC が先に変換を終えていれば `renderlink fetch JOB_ID` で取得でき、終わっていなければジョブをやり直します。

<a id="manual"></a>

## SSH の手動設定

<details>
<summary>2 を使わずに携帯型 PC を手動で設定する</summary>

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

SSH には Windows Hello の PIN と別の専用パスワードを使います。

</details>

## よくある質問

**動画はネットワークの外に出ますか？**
出ません。LAN 内の SSH で、ペアリングしたワーカーにだけ送られます。`--target local`、`cpu`、`gpu` は SSH 接続を一切行いません。

**1 本の長い動画を複数のマシンで分割できますか？**
できません。1 本の動画は 1 台で処理します。2 台目が効くのは複数ファイルのバッチです。

**メイン PC にすでに高速な GPU があります。使う意味はありますか？**
キューが 1 本増えます（上のベンチマークでは約 10%）。または `--target worker` でバッチ全体を任せ、メイン PC を空けておけます。

**対応している形式と設定は？**
入力：SDR の MP4、MOV、MKV、WebM。出力：H.264＋AAC。`share`（8 Mb/s）、`high`（固定品質、既定）、`master`（libx264 CRF 14）から選べます。HDR、字幕、HEVC/AV1 には未対応です。

**1 分ほどのショート動画をよく作ります。携帯型 PC に任せるべきですか？**
1 本ずつなら不要です。60 秒の動画は QSV のあるメイン PC で 22 秒、携帯型 PC では転送込みで 45 秒かかります。まとめて任せるか、メイン PC を空けたいときに使ってください。[単体の動画](#単体の動画)を参照してください。

**ファイルが上書きされることはありますか？**
ありません。出力名がすでにあれば処理を拒否し、元のファイルも変更しません。

**ZIP が未署名ですが安全ですか？**
リリースページの SHA-256 を照合するか、[uv](#uv-でインストール) でソースからインストールし、先にコードを読んでください。全体で約 1,000 行です。

**携帯型 PC は自分のアカウントのままでいいですか？**
はい。変換は SSH 経由で別の標準アカウント `RenderLink` として動くので、普段のアカウントでそのままゲームができます。

## コントリビュート

不具合の報告、動作確認の報告、プルリクエストは [Issues](https://github.com/lovemage/RenderLink/issues) で歓迎します。[セットアップとトラブルシューティング](docs/guide.md)と[ビルド手順](docs/build.md)も参照してください。テストは `python -m unittest discover -s tests -v` で実行できます。

⭐ RenderLink が役に立ったら、スターを付けていただけると他の人も見つけやすくなります。

## ライセンス

[MIT](LICENSE)
