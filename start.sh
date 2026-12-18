#!/bin/sh
cd "$(dirname "$0")" || exit 1
case "$1" in
  --preview) exec /usr/bin/python3 -B nova.py --preview ;;
  *) exec /usr/bin/python3 -B session.py "$@" ;;
esac
