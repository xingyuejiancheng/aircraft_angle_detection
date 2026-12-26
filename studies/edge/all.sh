#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash reproduce.sh
python3 gated.py
python3 finalview.py
