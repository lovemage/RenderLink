# Render one browser shot. The caller defines $ff, $root, $out, $query, $crf, $preset and $limit.
# The page is served from $root on 127.0.0.1 and streams raw RGBA frames back over one WebSocket
# (RenderLink capture contract, docs/capture.md). Frames go straight into FFmpeg's stdin.
$source = @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

namespace RenderLink {
public class Capture {
    readonly string root, ffmpeg, output, preset;
    readonly int crf;
    readonly ManualResetEvent finished = new ManualResetEvent(false);
    readonly StringBuilder log = new StringBuilder();
    TcpListener listener;
    Process encoder;
    int claimed;
    public int Frames, Expected = -1, Width, Height;
    public double Fps;
    public long Served;
    public string Error;

    public Capture(string root, string ffmpeg, string output, int crf, string preset) {
        this.root = Path.GetFullPath(root).TrimEnd('\\') + "\\";
        this.ffmpeg = ffmpeg; this.output = output; this.crf = crf; this.preset = preset;
    }

    public int Start() {
        listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        Thread t = new Thread(Accept); t.IsBackground = true; t.Start();
        return ((IPEndPoint)listener.LocalEndpoint).Port;
    }

    public bool Wait(int ms) { return finished.WaitOne(ms); }

    public void Stop() {
        try { listener.Stop(); } catch (Exception) { }
        Process p = encoder;
        if (p != null) { try { if (!p.HasExited) p.Kill(); } catch (Exception) { } }
    }

    public string Report() {
        return string.Format(CultureInfo.InvariantCulture,
            "{{\"frames\":{0},\"width\":{1},\"height\":{2},\"fps\":{3},\"served_bytes\":{4}}}",
            Frames, Width, Height, Fps, Served);
    }

    void Fail(string message) {
        lock (log) { if (Error == null) Error = message; }
        finished.Set();
    }

    void Accept() {
        while (true) {
            TcpClient c;
            try { c = listener.AcceptTcpClient(); } catch (Exception) { return; }
            Thread t = new Thread(() => Handle(c)); t.IsBackground = true; t.Start();
        }
    }

    static string ReadHead(Stream s) {
        List<byte> b = new List<byte>();
        while (b.Count < 16384) {
            int x = s.ReadByte();
            if (x < 0) return null;
            b.Add((byte)x);
            int n = b.Count;
            if (n >= 4 && b[n - 4] == 13 && b[n - 3] == 10 && b[n - 2] == 13 && b[n - 1] == 10)
                return Encoding.ASCII.GetString(b.ToArray());
        }
        return null;
    }

    static void Reply(Stream s, int code, string type, byte[] body) {
        string head = "HTTP/1.1 " + code + (code == 200 ? " OK" : " Error") + "\r\nContent-Type: " + type +
            "\r\nContent-Length: " + body.Length + "\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n";
        byte[] h = Encoding.ASCII.GetBytes(head);
        s.Write(h, 0, h.Length); s.Write(body, 0, body.Length); s.Flush();
    }

    static string Mime(string path) {
        switch (Path.GetExtension(path).ToLowerInvariant()) {
            case ".html": return "text/html; charset=utf-8";
            case ".js": case ".mjs": return "text/javascript; charset=utf-8";
            case ".css": return "text/css; charset=utf-8";
            case ".json": return "application/json";
            case ".wasm": return "application/wasm";
            case ".svg": return "image/svg+xml";
            case ".png": return "image/png";
            case ".jpg": case ".jpeg": return "image/jpeg";
            case ".webp": return "image/webp";
            case ".ttf": return "font/ttf";
            case ".otf": return "font/otf";
            case ".woff": return "font/woff";
            case ".woff2": return "font/woff2";
            case ".hdr": case ".exr": case ".glb": case ".bin": case ".ktx2": return "application/octet-stream";
            default: return "application/octet-stream";
        }
    }

    void Handle(TcpClient c) {
        bool socket = false;
        try {
            using (c) {
                c.NoDelay = true;
                NetworkStream s = c.GetStream();
                string head = ReadHead(s);
                if (head == null) return;
                string[] lines = head.Split(new string[] { "\r\n" }, StringSplitOptions.None);
                string[] parts = lines[0].Split(' ');
                if (parts.Length < 2 || parts[0] != "GET") { Reply(s, 405, "text/plain", Encoding.ASCII.GetBytes("GET only")); return; }
                string path = parts[1];
                int q = path.IndexOf('?');
                if (q >= 0) path = path.Substring(0, q);
                string key = null;
                foreach (string l in lines)
                    if (l.StartsWith("Sec-WebSocket-Key:", StringComparison.OrdinalIgnoreCase)) key = l.Substring(18).Trim();
                if (path == "/renderlink" && key != null) {
                    if (Interlocked.Exchange(ref claimed, 1) == 1) { Reply(s, 409, "text/plain", Encoding.ASCII.GetBytes("busy")); return; }
                    socket = true;
                    Pump(s, key);
                    return;
                }
                Serve(s, Uri.UnescapeDataString(path));
            }
        } catch (Exception e) {
            if (socket) Fail("Capture connection failed after " + Frames + " frames: " + e.Message + Tail());
        }
    }

    void Serve(Stream s, string path) {
        string rel = path.TrimStart('/');
        if (rel.Length == 0) rel = "index.html";
        string full = null;
        try { full = Path.GetFullPath(Path.Combine(root, rel.Replace('/', '\\'))); } catch (Exception) { }
        if (full == null || !full.StartsWith(root, StringComparison.OrdinalIgnoreCase) || !File.Exists(full)) {
            Reply(s, 404, "text/plain", Encoding.ASCII.GetBytes("not found")); return;
        }
        byte[] body = File.ReadAllBytes(full);
        Interlocked.Add(ref Served, body.Length);
        Reply(s, 200, Mime(full), body);
    }

    static void Exact(Stream s, byte[] b, int off, int n) {
        while (n > 0) {
            int r = s.Read(b, off, n);
            if (r <= 0) throw new EndOfStreamException("page closed the socket");
            off += r; n -= r;
        }
    }

    static void Send(Stream s, int op, byte[] payload) {
        // Server frames are never masked. Control and ack messages stay short.
        byte[] h = payload.Length < 126 ? new byte[] { (byte)(0x80 | op), (byte)payload.Length }
            : new byte[] { (byte)(0x80 | op), 126, (byte)(payload.Length >> 8), (byte)payload.Length };
        s.Write(h, 0, h.Length); s.Write(payload, 0, payload.Length); s.Flush();
    }

    static int Number(string json, string name, int fallback) {
        Match m = Regex.Match(json, "\"" + name + "\"\\s*:\\s*([0-9]+(?:\\.[0-9]+)?)");
        return m.Success ? (int)Math.Round(double.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture)) : fallback;
    }

    void Header(string json) {
        Width = Number(json, "width", 0); Height = Number(json, "height", 0); Expected = Number(json, "frames", 0);
        Match f = Regex.Match(json, "\"fps\"\\s*:\\s*([0-9]+(?:\\.[0-9]+)?)");
        Fps = f.Success ? double.Parse(f.Groups[1].Value, CultureInfo.InvariantCulture) : 0;
        bool flip = Regex.IsMatch(json, "\"flip\"\\s*:\\s*true");
        if (Width < 16 || Height < 16 || Width > 8192 || Height > 8192 || Width % 2 == 1 || Height % 2 == 1)
            throw new InvalidDataException("bad frame size");
        if (Fps < 1 || Fps > 240 || Expected < 1 || Expected > 200000) throw new InvalidDataException("bad fps or frame count");
        string args = string.Format(CultureInfo.InvariantCulture,
            "-hide_banner -loglevel error -y -f rawvideo -pix_fmt rgba -s {0}x{1} -r {2} -i - " +
            "-vf {3}scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset {4} -crf {5} " +
            "-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart -f mp4 \"{6}\"",
            Width, Height, Fps, flip ? "vflip," : "", preset, crf, output);
        ProcessStartInfo info = new ProcessStartInfo(ffmpeg, args);
        info.UseShellExecute = false; info.CreateNoWindow = true;
        info.RedirectStandardInput = true; info.RedirectStandardError = true;
        Process p = new Process(); p.StartInfo = info;
        p.ErrorDataReceived += (o, e) => { if (e.Data != null) lock (log) { if (log.Length < 8000) log.AppendLine(e.Data); } };
        p.Start(); p.BeginErrorReadLine();
        encoder = p;
    }

    string Tail() {
        lock (log) { string t = log.ToString().Trim(); return t.Length == 0 ? "" : " | FFmpeg: " + (t.Length > 1200 ? t.Substring(t.Length - 1200) : t); }
    }

    bool Text(Stream s, string text) {
        if (text.StartsWith("{") && encoder == null) { Header(text); return false; }
        if (text == "done") {
            if (encoder == null) throw new InvalidDataException("done before header");
            encoder.StandardInput.BaseStream.Close();
            if (!encoder.WaitForExit(1800000)) throw new TimeoutException("FFmpeg did not finish");
            encoder.WaitForExit();
            if (encoder.ExitCode != 0) throw new InvalidDataException("FFmpeg exited " + encoder.ExitCode + Tail());
            if (Frames != Expected) throw new InvalidDataException("received " + Frames + " of " + Expected + " frames");
            try { Send(s, 1, Encoding.ASCII.GetBytes("bye")); } catch (Exception) { }
            finished.Set();
            return true;
        }
        if (text.StartsWith("error:")) { Fail("Page error: " + text.Substring(6)); return true; }
        throw new InvalidDataException("unexpected message");
    }

    void Pump(NetworkStream s, string key) {
        string accept = Convert.ToBase64String(SHA1.Create().ComputeHash(Encoding.ASCII.GetBytes(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")));
        byte[] h = Encoding.ASCII.GetBytes("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + accept + "\r\n\r\n");
        s.Write(h, 0, h.Length); s.Flush();
        byte[] msg = new byte[1 << 16]; int msgLen = 0, msgOp = 0;
        byte[] two = new byte[8], mask = new byte[4];
        byte[] ok = Encoding.ASCII.GetBytes("ok");
        while (true) {
            Exact(s, two, 0, 2);
            bool fin = (two[0] & 0x80) != 0, masked = (two[1] & 0x80) != 0;
            int op = two[0] & 15;
            long len = two[1] & 127;
            if (len == 126) { Exact(s, two, 0, 2); len = (two[0] << 8) | two[1]; }
            else if (len == 127) { Exact(s, two, 0, 8); len = 0; for (int i = 0; i < 8; i++) len = (len << 8) | two[i]; }
            if (len > 256L * 1024 * 1024) throw new InvalidDataException("frame too large");
            if (masked) Exact(s, mask, 0, 4);
            if (op >= 8) {
                byte[] ctl = new byte[len]; Exact(s, ctl, 0, (int)len);
                if (masked) for (int i = 0; i < ctl.Length; i++) ctl[i] ^= mask[i & 3];
                if (op == 8) throw new EndOfStreamException("page closed the socket");
                if (op == 9) Send(s, 10, ctl);
                continue;
            }
            if (op != 0) { msgOp = op; msgLen = 0; }
            if (msgLen + len > msg.Length) Array.Resize(ref msg, (int)(msgLen + len));
            Exact(s, msg, msgLen, (int)len);
            if (masked) for (int i = 0; i < len; i++) msg[msgLen + i] ^= mask[i & 3];
            msgLen += (int)len;
            if (!fin) continue;
            if (msgOp == 2) {
                if (encoder == null) throw new InvalidDataException("frame before header");
                if (msgLen != Width * Height * 4) throw new InvalidDataException("frame has " + msgLen + " bytes");
                encoder.StandardInput.BaseStream.Write(msg, 0, msgLen);
                Frames++;
                Send(s, 1, ok);
            } else if (msgOp == 1) {
                if (Text(s, Encoding.UTF8.GetString(msg, 0, msgLen))) return;
            }
        }
    }
}
}
'@
# Chrome first: on some PCs Edge applies the display's colour management to WebGL output.
$edge = @(
    (Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'),
    (Join-Path ${env:ProgramFiles(x86)} 'Google\Chrome\Application\chrome.exe'),
    (Join-Path $env:LOCALAPPDATA 'Google\Chrome\Application\chrome.exe'),
    (Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'),
    (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe'),
    (Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\Application\msedge.exe')
) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if ($browserPath) { $edge = $browserPath }
if (!$edge) { throw 'Google Chrome or Microsoft Edge missing' }
if (!(Test-Path -LiteralPath (Join-Path $root 'index.html'))) { throw 'Bundle has no index.html' }
if (!('RenderLink.Capture' -as [type])) { Add-Type -TypeDefinition $source -Language CSharp }
$cap = New-Object RenderLink.Capture($root, $ff, $out, $crf, $preset)
$port = $cap.Start()
$userdir = Join-Path ([IO.Path]::GetTempPath()) ('renderlink-edge-' + [guid]::NewGuid().ToString('N'))
# A profile without this record makes Chrome and Edge try a blank-password logon at startup. Windows counts
# each one as a failed logon, so about ten shots lock the account and SSH resets every connection for 10 minutes.
New-Item -ItemType Directory -Path $userdir | Out-Null
[IO.File]::WriteAllText((Join-Path $userdir 'Local State'), '{"password_manager":{"os_password_blank":false,"os_password_last_changed":"99999999999999999"}}')
$ws = [uri]::EscapeDataString("ws://127.0.0.1:$port/renderlink")
$url = "http://127.0.0.1:$port/index.html?$query&renderlink=$ws"
if (!$angle) { $angle = 'd3d11' }
$flags = @('--headless=new', '--force-color-profile=srgb', "--use-angle=$angle", '--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-vsync',
    '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync',
    '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--window-size=1280,720',
    "--user-data-dir=$userdir")
if ($extraFlags) { $flags += $extraFlags }
$flags += $url
$t0 = [Diagnostics.Stopwatch]::StartNew()
$browser = Start-Process -FilePath $edge -ArgumentList $flags -PassThru -WindowStyle Hidden
try { $done = $cap.Wait([int]$limit * 1000) }
finally {
    & cmd.exe /d /c "taskkill /T /F /PID $($browser.Id) >nul 2>&1"
    $cap.Stop()
    Start-Sleep -Milliseconds 400
    Remove-Item -LiteralPath $userdir -Recurse -Force -ErrorAction SilentlyContinue
}
if (!$done) { throw "Capture timed out after $($cap.Frames) frames" }
if ($cap.Error) { throw $cap.Error }
$cap.Report().TrimEnd('}') + ',"seconds":' + [math]::Round($t0.Elapsed.TotalSeconds, 1).ToString([Globalization.CultureInfo]::InvariantCulture) + '}'
