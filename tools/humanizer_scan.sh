#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python_bin="$project_dir/tools/.humanizer-venv/bin/python"
if [[ ! -x "$python_bin" ]]; then
  printf '%s\n' 'Нет окружения сканера. Создайте его и установите razdel и pymorphy3.' >&2
  exit 1
fi
exec "$python_bin" "$project_dir/.agents/skills/humanizer-ru/scripts/scan.py" "$@"
