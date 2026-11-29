"""Temporary LAN-only single-file setup delivery; no directory or shell access."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json
import time

root = Path(__file__).resolve().parents[2]
evidence = root / "output/runtime/network-sharing"
script_path = Path(__file__).with_name("alpha-cable-setup.sh")
deadline = time.monotonic() + 1800


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_):
        pass

    def reply(self, code, body=b""):
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Type", "text/plain")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.client_address[0] not in ("192.168.1.2", "192.168.137.2", "127.0.0.1") or self.path not in ("/a", "/s"):
            return self.reply(404)
        if self.path == "/s":
            public_key = (Path.home() / ".ssh/ascend_alpha_ed25519.pub").read_text().strip()
            if not public_key.startswith("ssh-ed25519 ") or "\n" in public_key or "'" in public_key:
                return self.reply(500)
            template = Path(__file__).with_name("alpha-ssh-bootstrap.sh.in").read_text()
            body = template.replace("@@PUBLIC_KEY@@", public_key).encode()
        else:
            body = script_path.read_bytes()
        self.reply(200, body.replace(b"\r\n", b"\n"))

    def do_POST(self):
        if self.client_address[0] != "192.168.137.2" or self.path != "/result":
            return self.reply(404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024:
                raise ValueError("size")
            result = json.loads(self.rfile.read(length))
            if set(result) != {"configured", "wired_https_exit", "wired_dns_exit"}:
                raise ValueError("fields")
            if result["configured"] is not True or any(type(result[k]) is not int or not 0 <= result[k] <= 255 for k in ("wired_https_exit", "wired_dns_exit")):
                raise ValueError("values")
            result.update(received_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), source_ip=self.client_address[0])
            text = json.dumps(result, indent=2)
            (evidence / ("alpha-linux-" + time.strftime("%Y%m%d-%H%M%S", time.gmtime()) + ".json")).write_text(text, encoding="utf-8")
            (evidence / "alpha-linux-result.json").write_text(text, encoding="utf-8")
        except (ValueError, TypeError, KeyError):
            return self.reply(400)
        self.reply(200, b"Results received.\n")


with HTTPServer(("0.0.0.0", 8787), Handler) as server:
    server.timeout = 1
    (evidence / "setup-server-ready.json").write_text(json.dumps({"port": 8787, "lifetime_seconds": 1800}), encoding="utf-8")
    while time.monotonic() < deadline:
        server.handle_request()
