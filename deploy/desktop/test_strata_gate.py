"""Self-check for strata_gate.py against a fake Strata: python deploy/desktop/test_strata_gate.py"""
import http.client
import json
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import strata_gate as g

seen = []


class FakeStrata(BaseHTTPRequestHandler):
    def _h(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        seen.append((self.command, self.path, dict(self.headers), body))
        if self.path in ("/health", "/metrics"):
            out = json.dumps({"status": "ok", "api_key": False, "live": {"state": "idle"}, "requests": [{"id": "x"}]}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
            return
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()  # stream, no length
        for i in range(3):
            self.wfile.write(f"data: {i}\n\n".encode()); self.wfile.flush()
    do_GET = do_POST = _h

    def log_message(self, *a):
        pass


def serve(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1]


def ask(port, method, path, body=None, key=None, origin=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    h = {"Content-Type": "application/json"}
    if key:
        h["Authorization"] = f"Bearer {key}"
    if origin:
        h["Origin"] = origin
    c.request(method, path, body=json.dumps(body).encode() if body is not None else None, headers=h)
    r = c.getresponse()
    return r.status, r.read()


def test_gate():
    up = serve(ThreadingHTTPServer(("127.0.0.1", 0), FakeStrata))
    keys = Path(tempfile.mkdtemp()) / "keys.txt"
    keys.write_text("friend-key-123\n\nsecond-key\n", encoding="utf-8")
    port = serve(ThreadingHTTPServer(("127.0.0.1", 0), g.make_handler(keys, f"127.0.0.1:{up}")))
    chat = {"model": "strata", "messages": [], "stream": True, "strata_mcp": True}

    assert ask(port, "POST", "/v1/chat/completions", chat)[0] == 401
    assert ask(port, "POST", "/v1/chat/completions", chat, key="wrong")[0] == 401
    n = len(seen)
    assert ask(port, "POST", "/v1/chat/completions", chat, key="friend-key-123", origin="http://192.168.1.171:8091") == \
        (200, b"data: 0\n\ndata: 1\n\ndata: 2\n\n")
    _, path, headers, body = seen[n]
    assert "strata_mcp" not in json.loads(body) and json.loads(body)["stream"] is True
    assert "Authorization" not in headers and "Origin" not in headers and headers["Host"] == f"127.0.0.1:{up}"
    assert ask(port, "POST", "/v1/messages", {"x": 1}, key="second-key")[0] == 200    # any listed key works
    for m, p in [("POST", "/settings"), ("POST", "/unload"), ("POST", "/v1/vram"), ("GET", "/workspace"),
                 ("POST", "/workspace/archive"), ("GET", "/mcp"), ("GET", "/config"), ("POST", "/slots/a")]:
        n = len(seen)
        assert ask(port, m, p, {}, key="friend-key-123")[0] == 403, p
        assert len(seen) == n, p                                                       # never reached Strata
    assert ask(port, "GET", "/")[0] == 200 and ask(port, "GET", "/web/app.js")[0] == 200
    status, out = ask(port, "GET", "/health")
    assert status == 200 and json.loads(out)["api_key"] is True                        # page asks for the key
    n = len(seen)
    status, out = ask(port, "GET", "/metrics?format=prometheus", key="friend-key-123")
    assert status == 200 and json.loads(out)["requests"] == [] and json.loads(out)["live"] == {"state": "idle"}
    assert seen[n][1] == "/metrics"                                                   # query dropped
    assert ask(port, "GET", "/metrics")[0] == 401 and ask(port, "GET", "/metrics/prometheus", key="friend-key-123")[0] == 403
    assert ask(port, "GET", "/v1/models")[0] == 401 and ask(port, "GET", "/status")[0] == 401
    keys.write_text("new-key\n", encoding="utf-8")                                     # edits apply without restart
    assert ask(port, "POST", "/v1/messages", {}, key="friend-key-123")[0] == 401
    print("strata gate self-check passed")


if __name__ == "__main__":
    test_gate()
