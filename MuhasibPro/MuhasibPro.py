#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MuhasibPro - ishe salma fayli.

Istifadə:
    python MuhasibPro.py                 -- adi ishə salma
    python MuhasibPro.py --port 9000     -- port göstərməklə
    python MuhasibPro.py --db D:\\baza\\firma.db
    python MuhasibPro.py --test          -- testləri ishə salmaq
"""

import os
import sys

# --- Windows konsolunda UTF-8 ---
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:      # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def default_db():
    if getattr(sys, "frozen", False):
        base = os.path.join(os.path.expanduser("~"), "MuhasibPro")
    else:
        base = os.path.join(HERE, "data")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "muhasibpro.db")


def main():
    args = sys.argv[1:]
    port = None
    db_path = None
    no_browser = False
    if "--test" in args:
        import unittest
        suite = unittest.defaultTestLoader.discover(os.path.join(HERE, "tests"))
        res = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if res.wasSuccessful() else 1
    for i, a in enumerate(args):
        if a == "--port" and i + 1 < len(args):
            port = int(args[i + 1])
        elif a == "--db" and i + 1 < len(args):
            db_path = args[i + 1]
        elif a == "--no-browser":
            no_browser = True

    from muhasibpro import server
    server.serve(db_path or default_db(), port=port, open_browser=not no_browser)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
