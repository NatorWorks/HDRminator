#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Lädt Python und alle Bibliotheken in die Ordner rt und xcb. Einmal vor dem ersten Start ausführen.
set -e
cd "$(dirname "$0")"; export MAMBA_ROOT_PREFIX="$PWD/mamba"
if [ ! -x mm/bin/micromamba ]; then mkdir -p mm; curl -fsSL https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.10.0-1.tar.bz2 | tar xj -C mm bin/micromamba; fi
[ -d rt ]  || ./mm/bin/micromamba create -y -q -p "$PWD/rt"  -c conda-forge "python=3.12" pip
[ -d xcb ] || ./mm/bin/micromamba create -y -q -p "$PWD/xcb" -c conda-forge xcb-util-cursor xcb-util-wm xcb-util-keysyms xcb-util-image xcb-util-renderutil libxkbcommon
./rt/bin/python -m pip install -q --no-deps -r requirements.txt
echo "Fertig. Starten mit: ./start.sh"
