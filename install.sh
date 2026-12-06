#!/bin/sh
# macOS / Linux setup. Windows uses install.cmd.
cd "$(dirname "$0")" || exit 1
fail() {
    echo "$1"
    echo "Setup failed. Check the message above, then run install.sh again."
    exit 1
}
# Rebuild the environment when it is missing or its Python was removed or upgraded.
if ! .runtime/bin/python -m pip --version >/dev/null 2>&1; then
    python=
    for candidate in python3 python3.14 python3.13 python3.12 python3.11; do
        if "$candidate" -c "import sys; sys.exit(sys.version_info < (3,11))" 2>/dev/null; then
            python=$candidate
            break
        fi
    done
    [ -n "$python" ] || fail "Python 3.11 or later is required: https://www.python.org/downloads/"
    "$python" -m venv --clear .runtime || fail "Could not create the Python environment."
fi
.runtime/bin/python -m pip --disable-pip-version-check install --only-binary=:all: --upgrade "yt-dlp[default]" imageio-ffmpeg || fail "Could not install the download engine."
.runtime/bin/python -I -B native/register.py || fail "Could not register the helper."
