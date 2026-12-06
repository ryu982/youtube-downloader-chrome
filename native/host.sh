#!/bin/sh
exec "$(dirname "$0")/../.runtime/bin/python" -I -B "$(dirname "$0")/host.py"
