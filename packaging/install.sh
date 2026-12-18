#!/bin/bash
set -eu
mkdir -p "$1/usr/bin" "$1/usr/share/doc/command-centre" "$1/usr/share/applications"
(echo '#!/usr/bin/python3'; cat "$2/centre.py") > "$1/usr/bin/command-centre"
chmod 755 "$1/usr/bin/command-centre"
cp "$2/LICENSE" "$2/README.md" "$1/usr/share/doc/command-centre"
cp "$2/command-centre.desktop" "$1/usr/share/applications"
