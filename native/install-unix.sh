#!/bin/sh
set -eu

case "$1:$(uname -s)" in
    mac:Darwin|linux:Linux) ;;
    *) echo "This installer is for $1." >&2; exit 1 ;;
esac

root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
runtime="$root/$1/.runtime"
# Also rebuild an environment left without pip, e.g. by a venv attempt made before python3-venv was installed.
if ! "$runtime/bin/python" -m pip --version >/dev/null 2>&1; then
    python3 -c 'import sys; sys.exit("Python 3.11 or later is required." if sys.version_info < (3, 11) else 0)'
    python3 -m venv --clear "$runtime"
fi
"$runtime/bin/python" -c 'import sys; sys.exit("Python 3.11 or later is required." if sys.version_info < (3, 11) else 0)'
"$runtime/bin/python" -m pip --disable-pip-version-check install --only-binary=:all: --upgrade 'yt-dlp[default]' imageio-ffmpeg
"$runtime/bin/python" -I -B "$root/native/register.py"
