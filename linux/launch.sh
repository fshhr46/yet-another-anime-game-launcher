#!/bin/sh
set -eu
here=$(dirname "$(readlink -f "$0")")
# Ubuntu's Tk supports Xft even when a shell environment shadows Python.
if [ -z "${YAAGL_TK_ROOT:-}" ] && /usr/bin/python3 -c 'import tkinter' 2>/dev/null; then
    exec /usr/bin/python3 "$here/yaagl.py" "$@"
fi
exec python3 "$here/yaagl.py" "$@"
