#!/bin/zsh
# Starts Taskbar Assistant in the background (logs to ./assistant.log)
cd "$(dirname "$0")"
# Python 3.15 venvs get the macOS "hidden" flag; Qt skips hidden files and then can't
# find its plugins. Clearing it is harmless (it only affects Finder).
chflags -R nohidden .venv 2>/dev/null
nohup .venv/bin/python assistant.py > assistant.log 2>&1 &
echo "Taskbar Assistant running (pid $!). Quit from the menu bar icon."
