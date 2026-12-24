import argparse
import json
import os
import signal
import sys
import time
from pathlib import Path

STATE_DIR = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "term_hud"
PID_FILE = STATE_DIR / "hud.pid"
META_FILE = STATE_DIR / "hud.meta.json"

def reset_terminal(tty_path: str, rows: int | None = None) -> None:
    try:
        with open(tty_path, "w", encoding="utf-8", errors="ignore") as tty:
            # Reset scroll region to full screen, clear bottom line, show cursor
            tty.write("\x1b[r\x1b[?25h")
            if rows:
                tty.write(f"\x1b[{rows};1H\x1b[2K")
            tty.flush()
    except OSError:
        pass

def is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False

def cmd_stop() -> int:
    meta = {}
    if META_FILE.exists():
        try:
            meta = json.loads(META_FILE.read_text(encoding="utf-8"))
        except Exception:
            meta = {}

    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            if is_alive(pid):
                os.kill(pid, signal.SIGTERM)
                for _ in range(20):
                    if not is_alive(pid):
                        break
                    time.sleep(0.05)
        except Exception:
            pass
        PID_FILE.unlink(missing_ok=True)

    tty_path = meta.get("tty") or "/dev/tty"
    reset_terminal(tty_path, meta.get("rows"))
    META_FILE.unlink(missing_ok=True)
    print("term-hud stopped.")
    return 0

def cmd_status() -> int:
    if PID_FILE.exists():
        pid = int(PID_FILE.read_text().strip())
        if is_alive(pid):
            print(f"RUNNING (pid={pid})")
            return 0
    print("STOPPED")
    return 1

def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stop")
    sub.add_parser("status")
    args = parser.parse_args()
    if args.cmd == "stop":
        return cmd_stop()
    if args.cmd == "status":
        return cmd_status()
    return 1

if __name__ == "__main__":
    sys.exit(main())
