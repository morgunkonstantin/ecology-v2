#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Черновики перевода.

  python3 build/i18n_draft.py show essay-x.html          — пронумерованные русские куски
  python3 build/i18n_draft.py load en essay-x.html f.txt — занести перевод (строки «номер|текст»)
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "build"))
import i18n_core as core  # noqa: E402

META = json.load(open("build/pages.json", encoding="utf-8"))


def segs(page):
    return core.segments(open(page, encoding="utf-8").read(), META[page])


def load(lang, page, path):
    ru = segs(page)
    got = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"(\d+)\|(.*)", line.rstrip("\n"))
        if m:
            got[int(m.group(1))] = m.group(2).strip()
    dst = "build/i18n/%s/%s.json" % (lang, page[:-5])
    old = json.load(open(dst, encoding="utf-8")) if os.path.exists(dst) else {}
    new, bad = {}, 0
    for i, r in enumerate(ru, 1):
        t = got.get(i, old.get(r))
        if not t:
            print("%s %s: нет перевода %d: %s" % (lang, page, i, r[:70]))
            bad += 1
            continue
        tags = lambda x: sorted(re.findall(r"</?(?!br)\w+>", x))
        if tags(r) != tags(t):
            print("%s %s: разметка не совпала в %d: %s / %s" % (lang, page, i, tags(r), tags(t)))
            bad += 1
        if core.CYR.search(t):
            print("%s %s: кириллица в %d: %s" % (lang, page, i, t[:80]))
        new[r] = t
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    json.dump(new, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%s %s: %d из %d кусков, замечаний %d" % (lang, page, len(new), len(ru), bad))


if __name__ == "__main__":
    if sys.argv[1] == "show":
        for p in sys.argv[2:]:
            print("### " + p)
            for i, x in enumerate(segs(p), 1):
                print("%d|%s" % (i, x))
    else:
        load(*sys.argv[2:5])
