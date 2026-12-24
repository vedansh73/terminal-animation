HUD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

hud-start() {
  local tty_path
  tty_path="$(tty 2>/dev/null || true)"
  if [ -z "$tty_path" ] || [ "$tty_path" = "not a tty" ]; then
    echo "No TTY detected."
    return 1
  fi
  PYTHONPATH="$HUD_DIR" python3 "$HUD_DIR/daemon.py" --tty "$tty_path" --fps "${1:-8}" --label "${2:-HUD}"
}

hud-stop() {
  PYTHONPATH="$HUD_DIR" python3 "$HUD_DIR/control.py" stop
}

hud-status() {
  PYTHONPATH="$HUD_DIR" python3 "$HUD_DIR/control.py" status
}
