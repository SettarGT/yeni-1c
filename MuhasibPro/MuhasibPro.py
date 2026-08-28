#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AGA - Mühasibat Proqramı (ishe salma fayli).

Istifadə:
    python MuhasibPro.py                 -- adi işə salma
    python MuhasibPro.py --port 9000     -- port göstərməklə
    python MuhasibPro.py --db D:\\AGA\\data   -- xüsusi data qovluğu
    python MuhasibPro.py --test          -- testləri işə salmaq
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


def default_data_dir():
    """Verilənlər qovluğunu qaytarır.

    Bütün şirkət bazaları bu qovluqda ayrıca .db fayllarında saxlanılır:
        companies.json     — şirkətlərin siyahısı
        company_1.db       — 1-ci şirkətin bazası
        company_2.db       — 2-ci şirkətin bazası
    """
    if getattr(sys, "frozen", False):
        # .exe kimi işlədikdə: İstifadəçi qovluğunda ~/AGA/data
        base = os.path.join(os.path.expanduser("~"), "AGA", "data")
    else:
        # Python ilə işlədikdə: proqramın öz qovluğunda ./data
        base = os.path.join(HERE, "data")
    os.makedirs(base, exist_ok=True)
    return base


def main():
    args = sys.argv[1:]
    port = None
    data_dir = None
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
            data_dir = args[i + 1]
        elif a == "--no-browser":
            no_browser = True

    from muhasibpro import server
    server.serve(data_dir or default_data_dir(), port=port, open_browser=not no_browser)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
