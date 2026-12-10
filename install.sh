#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$INSTALL_DIR"

echo "==> Creating virtual environment"
python3 -m venv .venv
source .venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

echo "==> Checking Ollama"
if command -v ollama >/dev/null 2>&1; then
  MODEL=$(python3 -c "import yaml;print(yaml.safe_load(open('config.yaml'))['scoring']['ollama']['model'])")
  echo "    Ensuring model $MODEL is available"
  ollama pull "$MODEL" || echo "    WARNING: could not pull $MODEL; install Ollama from https://ollama.com and run: ollama pull $MODEL"
else
  echo "    Ollama not found. Install from https://ollama.com then run:"
  echo "      ollama pull $(python3 -c "import yaml;print(yaml.safe_load(open('config.yaml'))['scoring']['ollama']['model'])")"
fi

echo "==> Testing configured sources"
python -m jobhunter --config config.yaml test-sources || \
  echo "    Some sources returned nothing; check config.yaml queries or your network."

read -r -p "==> Install launchd schedule (runs every N hours per config)? [y/N] " answer
if [[ "${answer:-n}" =~ ^[Yy]$ ]]; then
  INTERVAL_HOURS=$(python3 -c "import yaml;print(yaml.safe_load(open('config.yaml'))['schedule']['interval_hours'])")
  SECONDS_TOTAL=$((INTERVAL_HOURS * 3600))
  PLIST_SRC="$INSTALL_DIR/scheduler/com.jobhunter.agent.plist"
  PLIST_DST="$HOME/Library/LaunchAgents/com.jobhunter.agent.plist"
  sed -e "s|__VENV_BIN__|$INSTALL_DIR/.venv/bin|g" \
      -e "s|__INSTALL_DIR__|$INSTALL_DIR|g" \
      -e "s|__INTERVAL_SECONDS__|$SECONDS_TOTAL|g" \
      "$PLIST_SRC" > "$PLIST_DST"
  launchctl unload "$PLIST_DST" 2>/dev/null || true
  launchctl load "$PLIST_DST"
  echo "    Installed and loaded: $PLIST_DST (every ${INTERVAL_HOURS}h)"
  echo "    Remove later with: launchctl unload $PLIST_DST && rm $PLIST_DST"
fi

echo ""
echo "==> Done. Try it:"
echo "     source .venv/bin/activate"
echo "     python -m jobhunter --config config.yaml run-dry"
echo "     python -m jobhunter --config config.yaml run"
