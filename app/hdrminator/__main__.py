# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import sys
def main():
    if '--version' in sys.argv:
        from . import VERSION; print('HDRminator',VERSION); return 0
    from .ui.main import run
    return run(sys.argv)
if __name__=='__main__': sys.exit(main())
