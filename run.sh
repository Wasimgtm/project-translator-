#!/usr/bin/env bash
# ============================================================
#  LonBridge - one-click start for macOS / Linux.
#  Run: ./run.sh   (first time: chmod +x run.sh)
#  Press Ctrl+C to stop the app.
# ============================================================
set -e
cd "$(dirname "$0")"

# 1. Find Python 3
if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
else
  echo "Python 3 was not found. Install Python 3.10 or newer from https://www.python.org/downloads/"
  exit 1
fi

# 2. Create the virtual environment the first time
if [ ! -x venv/bin/python ]; then
  echo "Creating virtual environment..."
  "$PY" -m venv venv
fi

# 3. Install Flask and pytest (quick if already installed)
echo "Installing requirements..."
venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt

# 4. Open the browser after 3 seconds, while the server starts
URL="http://127.0.0.1:5000"
( sleep 3
  if command -v open >/dev/null 2>&1; then open "$URL"          # macOS
  elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL" # Linux
  fi ) >/dev/null 2>&1 &

# 5. Start the app (debug mode only here, on your own laptop)
export LONBRIDGE_DEBUG=1
echo
echo "  LonBridge is running at $URL"
echo "  Press Ctrl+C to stop it."
echo
exec venv/bin/python app.py
