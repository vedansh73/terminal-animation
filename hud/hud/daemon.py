import argparse
import fcntl
import json
import os
import signal
import struct
import sys
import termios
import time
from pathlib import Path

from control import META_FILE, PID_FILE, STATE_DIR, reset_terminal
from renderer import ansi_strip_safe_bar

RUNNING = True

def handle_sig(signum, frame):
    global RUNNING
    RUNNING = False

def get_winsize(fd: int) -> tuple[int, int]:
    try:
        packed = fcntl.ioctl(fd, termios.TIOCGWINSZ, struct.pack("HHHH", 0, 0, 0, 0))
        rows, cols, _, _ = struct.unpack("HHHH", packed)
        return max(5, rows), max(20, cols)
    except OSError:
        return 24, 80

def daemonize() -> None:
    if os.fork() > 0:
        sys.exit(0)
    os.setsid()
    if os.fork() > 0:
        sys.exit(0)
    sys.stdin.close()
    devnull = os.open(os.devnull, os.O_RDWR)
    os.dup2(devnull, 1)
    os.dup2(devnull, 2)
    if devnull > 2:
        os.close(devnull)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tty", required=True)
    parser.add_argument("--fps", type=float, default=8.0)
    parser.add_argument("--label", default="ELVORIX-HUD")
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    # Stop existing instance cleanly first
    if PID_FILE.exists():
        try:
            old_pid = int(PID_FILE.read_text().strip())
            os.kill(old_pid, signal.SIGTERM)
            time.sleep(0.1)
        except Exception:
            pass

    daemonize()

    signal.signal(signal.SIGTERM, handle_sig)
    signal.signal(signal.SIGINT, handle_sig)

    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")

    fd = os.open(args.tty, os.O_RDWR | os.O_NOCTTY)
    rows, cols = get_winsize(fd)
    META_FILE.write_text(json.dumps({"tty": args.tty, "rows": rows}), encoding="utf-8")

    # Reserve bottom 1 row for animation; keep rows 1..(rows-1) for normal work
    scroll_bottom = rows - 1
    os.write(fd, f"\x1b7\x1b[1;{scroll_bottom}r\x1b[1;{scroll_bottom}H\x1b8".encode())

    tick = 0
    delay = 1.0 / max(1.0, args.fps)

    try:
        while RUNNING:
            rows, cols = get_winsize(fd)
            scroll_bottom = rows - 1
            line = ansi_strip_safe_bar(cols, tick, args.label)
            # Save cursor -> jump to last row -> clear -> draw -> restore cursor
            seq = f"\x1b7\x1b[{rows};1H\x1b[2K{line}\x1b8".encode("utf-8", errors="ignore")
            try:
                os.write(fd, seq)
            except OSError:
                break
            tick += 1
            time.sleep(delay)
    finally:
        reset_terminal(args.tty, rows)
        PID_FILE.unlink(missing_ok=True)
        META_FILE.unlink(missing_ok=True)
        os.close(fd)

    return 0

if __name__ == "__main__":
    sys.exit(main())
