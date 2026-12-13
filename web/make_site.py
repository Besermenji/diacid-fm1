#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments
"""The package format helpers tools/make_pages.py uses, from Felucca's web/make_site.py (its site builder, with the
installer page index_pkg.html and the editor, is not part of this tree):

  strip_module(src)   a JS module's source without its import / export lines, to inline in a page
  product_of(raw)     a package's identity (FM-1_8010700): one marker byte after each of the first 20 blocks
                      (fm1pkg.js productOf)
"""
import re

BLOCKS, BLK, KEEP = 20, 0x30, 0x2F


def strip_module(src):
    src = re.sub(r"^export\s+", "", src, flags=re.M)
    return re.sub(r"^import .*?;\n", "", src, flags=re.M)


def product_of(raw):
    """the package identity: one marker byte after each of the first 20 blocks (fm1pkg.js productOf)"""
    return "".join(chr((m - i - 1) & 0xFF) for i in range(BLOCKS) if (m := raw[i * BLK + KEEP]) != 0x7D)
