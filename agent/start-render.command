#!/bin/bash
# Мак с Blender: берёт только задачи с "requires: blender" из общей очереди.
set -uo pipefail
cd "$(dirname "$0")"

if [ -f agent.env ]; then
  set -a
  . ./agent.env
  set +a
fi

NAME="${1:-$(whoami)-render}"
python3 runner.py --check
if ! ls /Applications/Blender.app/Contents/MacOS/Blender >/dev/null 2>&1 && ! command -v blender >/dev/null 2>&1; then
  echo
  echo "Blender не найден. Установите: brew install --cask blender"
  read -r -p "Enter, чтобы закрыть..."
  exit 1
fi
echo
read -r -p "Enter, чтобы запустить рендер (Ctrl-C — отмена)... "
caffeinate -is python3 -u runner.py --mode git --name "$NAME" --only blender --watch
echo
read -r -p "Enter, чтобы закрыть..."
