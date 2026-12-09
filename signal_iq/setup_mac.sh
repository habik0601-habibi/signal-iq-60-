#!/bin/bash
# Signal-IQ one-time setup on macOS (Homebrew required: https://brew.sh)
#   cd signal_iq && ./setup_mac.sh
# Installs Python 3.11 and Node if missing, creates venv/, installs the Python
# packages and the dashboard's npm packages.  Safe to run again.
set -e
cd "$(dirname "$0")"

if ! command -v brew >/dev/null 2>&1; then
    echo "Homebrew not found. Install it from https://brew.sh and run this again."
    exit 1
fi

command -v python3.11 >/dev/null 2>&1 || brew install python@3.11
command -v node >/dev/null 2>&1 || brew install node

if [ ! -x venv/bin/python ]; then
    echo "Creating venv ..."
    python3.11 -m venv venv
fi
echo "Installing Python packages (torch is large, this takes a while) ..."
venv/bin/python -m pip install --upgrade pip
venv/bin/python -m pip install -r requirements.txt

echo "Installing dashboard packages ..."
(cd frontend && npm install)

echo
echo "Setup done. Start the demo with:  ./start_all.sh   (or ./start_all.sh video)"
