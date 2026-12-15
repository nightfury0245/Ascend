"""Key-checked door to the desktop's Strata for other laptops on the home Wi-Fi.

Strata itself stays key-free on 127.0.0.1:8080, because Ascend reaches it through the SSH bridge without a key.
This gate listens on the network, asks for a key from the keys file (one per line), never forwards Strata's
settings/load/workspace controls, and strips "strata_mcp" so a guest can't make the model run tools on this PC.
Usage: python strata_gate.py KEYS_FILE [--port 8091] [--upstream 127.0.0.1:8080]
"""
import argparse
import hmac
import http.client
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OPEN = ("", "/health", "/api/health")                  # the chat page and its readiness check
OPEN_PREFIX = ("/web/", "/fonts/")                     # the chat page's own files
BLOCKED = ("/settings", "/config", "/workspace", "/mcp", "/metrics/prometheus", "/load", "/unload", "/v1/load", "/v1/unload",
           "/v1/vram", "/slots", "/api/requests", "/api-monitor", "/v1/telemetry", "/tool-media")
# answers rewritten on the way out: the page asks for a key; a guest sees load and speed, not others' requests
REWRITE = {"/health": lambda j: {**j, "api_key": True}, "/api/health": lambda j: {**j, "api_key": True},
           "/metrics": lambda j: {**j, "requests": []}}
HOP = {"host", "origin", "referer", "authorization", "x-api-key", "connection", "keep-alive", "content-length",
       "transfer-encoding", "te", "upgrade", "proxy-authorization"}


def route(method: str, path: str) -> str:
    """'open', 'blocked' or 'key' for a request path (query already removed)."""
    p = path.rstrip("/")
    if any(p == b or p.startswith(b + "/") for b in BLOCKED):
        return "blocked"
    if method in ("GET", "HEAD") and (p in OPEN or p.startswith(OPEN_PREFIX)):
        return "open"
    return "key"


def given_key(headers) -> str:
    auth = headers.get("Authorization", "")
    return auth[7:].strip() if auth.lower().startswith("bearer ") else headers.get("x-api-key", "").strip()


def key_ok(given: str, keys: list[str]) -> bool:
    return bool(given) and any(hmac.compare_digest(given.encode(), k.encode()) for k in keys)


def without_tools(body: bytes) -> bytes:
    try:
        data = json.loads(body)
    except ValueError:
        return body
    if isinstance(data, dict) and "strata_mcp" in data:
        data.pop("strata_mcp")
        return json.dumps(data).encode()
    return body


def make_handler(keys_file: Path, upstream: str):
    class Gate(BaseHTTPRequestHandler):
        def _send(self, code: int, msg: str):
            body = json.dumps({"error": {"type": {401: "authentication_error", 403: "permission_error"}.get(code, "api_error"),
                                         "message": msg}}).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _proxy(self):
            path = self.path.split("?")[0]
            kind = route(self.command, path)
            if kind == "blocked":
                return self._send(403, "not available through the network gate")
            if kind == "key":
                keys = [k.strip() for k in keys_file.read_text(encoding="utf-8").splitlines() if k.strip()]
                if not key_ok(given_key(self.headers), keys):
                    return self._send(401, "missing or wrong API key")
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.command == "POST":
                body = without_tools(body)
            headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
            headers["Host"] = upstream
            rewrite = REWRITE.get(path.rstrip("/"))
            target = path if rewrite else self.path            # no query: /metrics stays JSON, never the text format
            if rewrite:
                headers.pop("Accept", None)
            conn = http.client.HTTPConnection(upstream, timeout=900)   # long answers take minutes
            try:
                conn.request(self.command, target, body=body or None, headers=headers)
                r = conn.getresponse()
            except OSError:
                return self._send(502, "Strata is not running right now")
            data = r.read() if rewrite else None
            if data is not None:
                try:
                    data = json.dumps(rewrite(json.loads(data))).encode()
                except (ValueError, TypeError):
                    data = b"{}"                                # never pass an unexpected body through unchanged
            self.send_response(r.status)
            for k, v in r.getheaders():
                if k.lower() not in HOP:
                    self.send_header(k, v)
            if data is not None:
                self.send_header("Content-Length", str(len(data)))
            self.send_header("Connection", "close")            # HTTP/1.0: the end of a stream is the close
            self.end_headers()
            if data is not None:
                self.wfile.write(data)
            else:
                while chunk := r.read1(65536):
                    self.wfile.write(chunk)
                    self.wfile.flush()
            conn.close()

        do_GET = do_POST = do_HEAD = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _proxy

        def log_message(self, fmt, *args):                    # one line per request, never headers or keys
            print(f"{self.client_address[0]} {self.command} {self.path.split('?')[0]} -> {args[1] if len(args) > 1 else ''}", flush=True)

    return Gate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keys_file", type=Path)
    ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--upstream", default="127.0.0.1:8080")
    a = ap.parse_args()
    if not a.keys_file.is_file():
        raise SystemExit(f"keys file missing: {a.keys_file}")
    ThreadingHTTPServer((a.host, a.port), make_handler(a.keys_file, a.upstream)).serve_forever()


if __name__ == "__main__":
    main()
