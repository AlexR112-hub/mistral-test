#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET_DIR="${JOBHUNTER_INSTALL_DIR:-/Users/javris/mistraljobhuntertest}"

echo "==> Creating install directory: $TARGET_DIR"
mkdir -p "$TARGET_DIR"

echo "==> Copying project files from $SOURCE_DIR"
(cd "$SOURCE_DIR" && tar cf - \
    --exclude .git \
    --exclude .venv \
    --exclude data \
    --exclude digests \
    --exclude __pycache__ \
    --exclude .pytest_cache \
    .) | (cd "$TARGET_DIR" && tar xf -)

cd "$TARGET_DIR"

echo "==> Creating virtual environment"
python3 -m venv .venv
source .venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

echo "==> Checking local model server (OMLX)"
if [ -f .env ]; then set -a; source .env; set +a; fi
python3 - <<'PY'
import httpx, os, yaml
local = yaml.safe_load(open("config.yaml"))["scoring"]["local"]
url = local["url"].rstrip("/")
headers = {}
key_env = local.get("api_key_env", "")
key = os.environ.get(key_env, "") if key_env else ""
if key:
    headers["Authorization"] = f"Bearer {key}"
try:
    r = httpx.get(f"{url}/v1/models", headers=headers, timeout=5)
    r.raise_for_status()
    ids = [m.get("id") for m in r.json().get("data", []) if m.get("id")]
    print(f"    Server OK at {url}; available models: {ids}")
    want = str(local.get("model", "auto"))
    if want != "auto" and want not in ids:
        print(f"    WARNING: configured model '{want}' not served; set model: auto in config.yaml or load it in OMLX")
except Exception as exc:
    print(f"    WARNING: no local model server reachable at {url} ({exc})")
    print("    Start your OMLX server before running the agent, e.g.:")
    print("      omlx serve --model <model-path> --port 8000")
PY

echo "==> Testing configured sources"
python -m jobhunter --config config.yaml test-sources || \
  echo "    Some sources returned nothing; check config.yaml queries or your network."

read -r -p "==> Install launchd schedule (runs every N hours per config)? [y/N] " answer
if [[ "${answer:-n}" =~ ^[Yy]$ ]]; then
  INTERVAL_HOURS=$(python3 -c "import yaml;print(yaml.safe_load(open('config.yaml'))['schedule']['interval_hours'])")
  SECONDS_TOTAL=$((INTERVAL_HOURS * 3600))
  PLIST_SRC="$TARGET_DIR/scheduler/com.jobhunter.agent.plist"
  PLIST_DST="$HOME/Library/LaunchAgents/com.jobhunter.agent.plist"
  sed -e "s|__VENV_BIN__|$TARGET_DIR/.venv/bin|g" \
      -e "s|__INSTALL_DIR__|$TARGET_DIR|g" \
      -e "s|__INTERVAL_SECONDS__|$SECONDS_TOTAL|g" \
      "$PLIST_SRC" > "$PLIST_DST"
  launchctl unload "$PLIST_DST" 2>/dev/null || true
  launchctl load "$PLIST_DST"
  echo "    Installed and loaded: $PLIST_DST (every ${INTERVAL_HOURS}h)"
  echo "    Remove later with: launchctl unload $PLIST_DST && rm $PLIST_DST"
fi

echo ""
echo "==> Done. Installed in $TARGET_DIR. Try it:"
echo "     cd $TARGET_DIR"
echo "     source .venv/bin/activate"
echo "     python -m jobhunter --config config.yaml run-dry"
echo "     python -m jobhunter --config config.yaml run"
