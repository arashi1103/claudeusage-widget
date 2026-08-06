#!/bin/bash
# Launches the Claude usage widget on macOS.
# First run installs dependencies (pywebview + pyobjc backend for its native Cocoa window).
cd "$(dirname "$0")"

if ! python3 -c "import webview" 2>/dev/null; then
    pip3 install pywebview pyobjc
fi

nohup python3 widget.py >/tmp/claude-usage-widget.log 2>&1 &
