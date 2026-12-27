#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
D="$(cd "$(dirname "$0")" && pwd)"; PYTHONPATH="$D/app" exec "$D/rt/bin/python" -s -m hdrminator "$@"
