#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1C:Jet (Türkçe / Azərbaycanca) — Kök İşəsalma Skripti.
KonfigürasyonaGöreRapor.txt əsasında qurulmuşdur.
"""

import os
import sys

HERE = os.path.abspath(os.path.dirname(__file__))
MUHASIB_DIR = os.path.join(HERE, "MuhasibPro")
sys.path.insert(0, MUHASIB_DIR)

if __name__ == "__main__":
    from MuhasibPro import main
    sys.exit(main())
