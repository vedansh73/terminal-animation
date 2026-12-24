import random
import time

GLYPHS = "01アイウエオカキクケコ<>/\\[]{}#@$%"

def ansi_strip_safe_bar(width: int, tick: int, label: str = "HUD") -> str:
    width = max(24, width)
    stream = "".join(random.choice(GLYPHS) for _ in range(max(8, width - len(label) - 18)))
    ts = time.strftime("%H:%M:%S")
    bar = f"[{label}] {ts} | {stream}"[:width]
    # Dim cyan/green styling without moving cursor permanently
    return f"\x1b[38;5;42m{bar}\x1b[0m"
