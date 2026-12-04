#!/usr/bin/env bash
# fp: search the local Formalpedia index (prove2.me statements). See ./fp --help.
here=$(cd "$(dirname "$(readlink -f "$0")")" && pwd -P)
py=${FP_PYTHON:-$( [ -x "$here/pyenv/bin/python3" ] && echo "$here/pyenv/bin/python3" || echo python3 )}
exec "$py" -I "$here/fp.py" "$@"
