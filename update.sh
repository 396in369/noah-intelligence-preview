#!/bin/sh
set -e
cd "$(dirname "$0")"
python3 collect.py
git add data.json index.html collect.py README.md update.sh
git diff --cached --quiet || { git commit -m "update intelligence data"; git push; }
