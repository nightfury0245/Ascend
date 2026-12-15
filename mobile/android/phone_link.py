"""Keeps the paired phones reaching Ascend: reconnects wireless ADB and restores the tcp:18080 forwarding.

Run by deploy/desktop/standby.ps1. adb's mDNS discovery finds nothing on this PC, so a missing phone's
wireless-debugging port is found by probing its own address. Never pairs, never changes phone settings.
Usage: python phone_link.py [--once]
"""
import asyncio
import os
import shutil
import subprocess
import sys
import time

PHONES = ("192.168.1.3", "192.168.1.10")   # the two authorized phones (see mobile/android/README.md)
PORTS = range(30000, 50000)                  # Android's wireless-debugging connect ports seen so far: 37355-46125
ENV = {**os.environ, "ANDROID_ADB_SERVER_PORT": "5038"}   # Iriun Webcam's adb holds 5037
ADB = shutil.which("adb") or "adb"
RESCAN_S = 120                               # a missing phone is probed at most this often
known_port: dict[str, int] = {}
next_scan: dict[str, float] = {}


def adb(*args, timeout=20) -> str:
    try:
        r = subprocess.run([ADB, *args], env=ENV, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return ""


def devices() -> dict[str, str]:
    """serial -> state, for ip:port serials."""
    out = {}
    for line in adb("devices").splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and ":" in parts[0]:
            out[parts[0]] = parts[1]
    return out


async def _open(host: str, port: int, sem) -> int | None:
    async with sem:
        try:
            _, w = await asyncio.wait_for(asyncio.open_connection(host, port), 0.6)
            w.close()
            return port
        except (OSError, asyncio.TimeoutError):
            return None


def open_ports(host: str) -> list[int]:
    async def scan():
        sem = asyncio.Semaphore(800)
        return [p for p in await asyncio.gather(*(_open(host, p, sem) for p in PORTS)) if p]
    return asyncio.run(scan())


def ensure(host: str, log) -> bool:
    state = devices()
    serial = next((s for s, st in state.items() if s.startswith(host + ":") and st == "device"), None)
    for s, st in state.items():                       # a dead endpoint blocks nothing, but clear it for the log
        if s.startswith(host + ":") and st != "device":
            adb("disconnect", s)
    if not serial:
        if time.monotonic() < next_scan.get(host, 0):
            return False
        next_scan[host] = time.monotonic() + RESCAN_S
        candidates = [known_port[host]] if host in known_port else []
        for port in candidates + [p for p in open_ports(host) if p not in candidates]:
            if "connected to" in adb("connect", f"{host}:{port}") and devices().get(f"{host}:{port}") == "device":
                serial, known_port[host] = f"{host}:{port}", port
                log(f"{host}: connected on {port}")
                break
        else:
            return False
    if "tcp:18080" not in adb("-s", serial, "reverse", "--list"):
        adb("-s", serial, "reverse", "tcp:18080", "tcp:18080")
        log(f"{host}: forwarding restored")
    return "tcp:18080" in adb("-s", serial, "reverse", "--list")


def main():
    once = "--once" in sys.argv
    log = lambda m: print(time.strftime("%Y-%m-%d %H:%M:%S"), m, flush=True)
    last = {}
    while True:
        for host in PHONES:
            ok = ensure(host, log)
            if ok != last.get(host):
                log(f"{host}: {'linked' if ok else 'not reachable or not paired (unlock it, or pair again if this persists)'}")
                last[host] = ok
        if once:
            return
        time.sleep(30)


if __name__ == "__main__":
    main()
