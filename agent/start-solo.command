#!/bin/bash
# Один Mac: 3 задачи параллельно. Двойной клик или ./start-solo.command
set -uo pipefail
cd "$(dirname "$0")"

if [ -f agent.env ]; then
  set -a
  . ./agent.env
  set +a
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "Нет python3. Выполните: xcode-select --install"
  read -r -p "Enter, чтобы закрыть..."
  exit 1
fi

python3 runner.py --check
echo
read -r -p "Enter, чтобы запустить (Ctrl-C — отмена)... "
caffeinate -i python3 -u runner.py --mode local --parallel 3
echo
echo "Готово. Задачи: tasks/done, ошибки: tasks/failed. Логи: ../agent-logs"
read -r -p "Enter, чтобы закрыть..."
