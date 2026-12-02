#!/bin/bash
# Пять маков: этот скрипт берёт задачи из общего git и делает одну за другой.
set -uo pipefail
cd "$(dirname "$0")"

if [ -f agent.env ]; then
  set -a
  . ./agent.env
  set +a
fi

NAME="${1:-$(whoami)}"
python3 runner.py --check
echo
echo "Имя в очереди: $NAME"
read -r -p "Enter, чтобы запустить (Ctrl-C — отмена)... "
caffeinate -i python3 -u runner.py --mode git --name "$NAME" --watch
echo
echo "Этот Mac больше не видит задач. Логи: ../agent-logs"
read -r -p "Enter, чтобы закрыть..."
