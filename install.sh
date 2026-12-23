#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
set -eu
cd -- "$(dirname -- "$0")"
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'from PyQt6 import QtPrintSupport, QtWidgets' >/dev/null 2>&1; then
    msg='Dolphin Print requires Python 3 and PyQt6 (Qt Print Support).

Arch / EndeavourOS: sudo pacman -S --needed python-pyqt6
Debian / Ubuntu: sudo apt install python3-pyqt6
Fedora: sudo dnf install python3-qt6

Please install the dependency, then try again.'
    printf '%s\n' "$msg" >&2
    if command -v kdialog >/dev/null 2>&1 && { [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; }; then
        kdialog --title 'Dolphin Print' --error "$msg"
    fi
    exit 1
fi
exec python3 ./dolphin_print.py --install
