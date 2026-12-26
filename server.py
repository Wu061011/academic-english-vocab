#!/usr/bin/env python3
"""Local server for the Academic English vocabulary app.

Serves the PWA on the local network so an iPhone on the same Wi-Fi can open it.
Also writes phone-access.html with QR codes for the IP and .local addresses.
"""
from __future__ import annotations

import argparse
import base64
import io
import os
import socket
import subprocess
import threading
import time
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(cmd: list[str]) -> str:
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return ""


def lan_ipv4() -> list[str]:
    ips: list[str] = []
    for iface in ("en0", "en1", "en2"):
        ip = run(["ipconfig", "getifaddr", iface])
        if ip and ip not in ips and not ip.startswith("127."):
            ips.append(ip)
    if not ips:
        for line in run(["ifconfig"]).splitlines():
            line = line.strip()
            if line.startswith("inet ") and "127.0.0.1" not in line:
                ip = line.split()[1]
                if ip not in ips:
                    ips.append(ip)
    if not ips:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            sock.close()
            if not ip.startswith("127."):
                ips.append(ip)
        except Exception:
            pass
    return ips


def mdns_hostname() -> str:
    host = run(["scutil", "--get", "LocalHostName"])
    if host:
        return f"{host}.local"
    name = socket.gethostname()
    return name if name.endswith(".local") else f"{name}.local"


def qr_data_uri(text: str) -> str:
    try:
        import qrcode  # type: ignore
        qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=3)
        qr.add_data(text)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#143f35", back_color="#fffefb").convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return ""


def write_phone_page(url: str, alt: str | None, qr: str, alt_qr: str) -> None:
    if alt and alt_qr:
        blocks = f"""
      <div class="qr-grid">
        <div class="qr-card">
          <div class="qr-label">推荐 · 当前 Wi‑Fi</div>
          <div class="qr-box"><img class="qr" src="{qr}" alt="手机访问二维码"></div>
          <code>{url}</code>
        </div>
        <div class="qr-card">
          <div class="qr-label">固定地址 · IP 变化时备用</div>
          <div class="qr-box"><img class="qr" src="{alt_qr}" alt="固定地址二维码"></div>
          <code>{alt}</code>
        </div>
      </div>"""
    else:
        blocks = f'<div class="qr-box single"><img class="qr" src="{qr}" alt="手机访问二维码"></div><div class="url">{url}</div>'

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#f2f7f4">
<title>手机访问 · 给排水学术英语背单词</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 30px 18px;
    color: #132d28; font-family: -apple-system,"PingFang SC","Hiragino Sans GB",system-ui,sans-serif;
    background: radial-gradient(900px 600px at 10% -10%, #e2f2eb, transparent 65%), #f2f7f4;
  }}
  .card {{
    width: min(94vw, 760px); padding: 30px; text-align: center; border: 1px solid #dce8e2;
    border-radius: 30px; background: #fffefb; box-shadow: 0 24px 70px rgba(19,55,47,.10);
  }}
  .mark {{
    width: 54px; height: 54px; margin: 0 auto 14px; border-radius: 16px; display: grid; place-items: center;
    color: #fff; font: 700 34px Georgia,serif; background: linear-gradient(145deg,#0d8071,#07524c);
    box-shadow: 0 12px 24px rgba(7,93,84,.22);
  }}
  .kicker {{ color: #0b7668; font-size: 10px; font-weight: 700; letter-spacing: .2em; }}
  h1 {{ margin: 10px 0 8px; font: 700 32px/1.2 Georgia,"Songti SC",serif; letter-spacing: -.02em; }}
  p {{ margin: 0; color: #6a8079; font-size: 13px; line-height: 1.8; }}
  .qr-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin: 22px 0 6px; }}
  .qr-card {{ padding: 14px 12px 12px; border: 1px solid #e2ebe7; border-radius: 21px; background: #f6faf8; }}
  .qr-label {{ margin-bottom: 8px; color: #0b7668; font-size: 10px; font-weight: 700; letter-spacing: .08em; }}
  .qr-box {{ width: 100%; aspect-ratio: 1; padding: 7px; border: 1px solid #dce8e2; border-radius: 15px; background: #fff; display: grid; place-items: center; }}
  .qr-box.single {{ width: min(72vw, 300px); margin: 22px auto 12px; }}
  .qr {{ width: 100%; height: 100%; display: block; }}
  .qr-card code {{ display: block; margin-top: 8px; color: #075a51; font: 600 10px/1.4 ui-monospace,Menlo,monospace; word-break: break-all; }}
  .url {{ display: inline-block; margin: 4px 0 12px; padding: 10px 14px; border-radius: 12px; background: #e4f3ed; color: #075a51; font: 600 15px/1.3 ui-monospace,Menlo,monospace; word-break: break-all; }}
  .steps {{ margin-top: 16px; padding: 15px 18px; border-radius: 16px; background: #f6faf8; text-align: left; }}
  .steps b {{ color: #132d28; }}
  .steps ol {{ margin: 0; padding-left: 20px; color: #4d615a; font-size: 13px; line-height: 1.95; }}
  .note {{ margin-top: 12px; color: #879990; font-size: 11px; line-height: 1.7; }}
  .actions {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 20px; }}
  a.btn {{ display: inline-flex; align-items: center; justify-content: center; padding: 12px 18px; border-radius: 13px; font-size: 13px; font-weight: 600; text-decoration: none; }}
  .btn-primary {{ background: #0b7668; color: #fff; }}
  .btn-light {{ border: 1px solid #c9dcd4; background: #fff; color: #132d28; }}
  .foot {{ margin-top: 19px; color: #9aaba4; font-size: 10px; letter-spacing: .05em; }}
  @media (max-width: 560px) {{
    .card {{ padding: 25px 17px; }} h1 {{ font-size: 27px; }} .qr-grid {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
  <main class="card">
    <div class="mark">Aa</div>
    <div class="kicker">IPHONE · SAFARI</div>
    <h1>用 iPhone 扫码背单词</h1>
    <p>让 iPhone 和这台 Mac 连同一个 Wi‑Fi，然后用 iPhone 相机扫码。先扫左边「当前 Wi‑Fi」；如果之后打不开，再扫右边固定地址。</p>
    {blocks}
    <div class="steps">
      <ol>
        <li>打开 iPhone 的<b>相机</b>，对准二维码。</li>
        <li>点弹出的链接，用 <b>Safari</b> 打开。</li>
        <li>点 Safari 底部的<b>分享</b> → <b>添加到主屏幕</b>，之后离线也能像 App 一样打开。</li>
      </ol>
    </div>
    <div class="note">学习进度保存在 iPhone 浏览器里，并与访问地址绑定。固定地址（.local）在 Mac 的 IP 变化后仍能保留同一份进度，但个别路由器会拦截 .local，此时使用当前 Wi‑Fi 的 IP 地址即可。</div>
    <div class="actions">
      <a class="btn btn-primary" href="./">在 Mac 上开始背单词</a>
      <a class="btn btn-light" href="{url}" target="_blank" rel="noreferrer">本机打开手机地址</a>
    </div>
    <div class="foot">Mac 终端窗口保持打开时手机才能访问；关闭终端即停止服务。</div>
  </main>
</body>
</html>"""
    (ROOT / "phone-access.html").write_text(html, encoding="utf-8")


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def log_message(self, fmt, *args):
        if args and str(args[1]) not in ("200", "304"):
            super().log_message(fmt, *args)


def find_port(start: int) -> int:
    port = start
    while port < start + 40:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("0.0.0.0", port))
                return port
            except OSError:
                port += 1
    raise RuntimeError("no free port")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8788)
    parser.add_argument("--open", choices=["qr", "app", "none"], default="qr")
    args = parser.parse_args()

    os.chdir(ROOT)
    port = find_port(args.port)
    ips = lan_ipv4()
    primary_ip = ips[0] if ips else None
    mdns = mdns_hostname()
    ip_url = f"http://{primary_ip}:{port}/" if primary_ip else None
    mdns_url = f"http://{mdns}:{port}/" if mdns else None
    primary = ip_url or mdns_url or f"http://127.0.0.1:{port}/"
    alt = mdns_url if (primary_ip and mdns_url and mdns_url != primary) else None

    qr = qr_data_uri(primary)
    alt_qr = qr_data_uri(alt) if alt else ""
    write_phone_page(primary, alt, qr, alt_qr)

    server = ThreadingHTTPServer(("0.0.0.0", port), partial(Handler, directory=str(ROOT)))
    print("")
    print("  给排水学术英语 · 背单词")
    print("  ───────────────────────────────")
    print(f"  Mac 本机   http://127.0.0.1:{port}/")
    print(f"  iPhone     {primary}")
    if alt:
        print(f"  固定地址   {alt}")
    print("")
    print("  iPhone 与 Mac 需连接同一 Wi‑Fi；首次若弹出防火墙提示请选“允许”。")
    print("  关闭这个终端窗口即停止本机服务。")
    print("")

    if args.open in ("qr", "app"):
        target = f"http://127.0.0.1:{port}/phone-access.html" if args.open == "qr" else f"http://127.0.0.1:{port}/"
        threading.Thread(target=lambda: (time.sleep(0.8), webbrowser.open(target)), daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
        server.shutdown()


if __name__ == "__main__":
    main()
