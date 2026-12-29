#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Списки слов и терминов для носителя языка: build/i18n/terms-sr.md и terms-en.md.

Данные — в build/i18n/terms.json: термин, русский оригинал, вопрос, ответ ("answer").
Цитата и ссылка берутся из самих переводов по выражению "find"; если термина
в переводах больше нет, скрипт об этом говорит.
Запуск из корня сайта:  python3 build/i18n_terms.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "build"))
import i18n_core as core  # noqa: E402

HEAD = {
    "sr": ("Reči i termini za proveru: srpski",
           "Tekstovi su prevedeni s ruskog. Molimo vas da pogledate izraze u tabeli: da li zvuče prirodno i da li "
           "postoji ustaljen srpski termin. Dovoljno je napisati broj i bolju varijantu, na primer: „6: pomeranje "
           "referentne tačke“. Ako je sve u redu, napišite „6: da“.",
           ("Br.", "Naš izbor", "Original", "U tekstu", "Pitanje", "Odgovor")),
    "en": ("Words and terms to check: English",
           "The texts were translated from Russian. Please look at the expressions below: do they sound natural, and is "
           "there an established English term? A number and a better version is enough, for example “6: strict nature "
           "reserve”. If it is fine, write “6: yes”.",
           ("No.", "Our choice", "Original", "In the text", "Question", "Answer")),
}


def sentences(lang):
    """(страница, предложение) по всем переводам; «О проекте» и ui.json — в конце."""
    files = sorted(glob.glob("build/i18n/%s/*.json" % lang), key=lambda f: ("about" in f, f))
    for f in files:
        page = os.path.basename(f)[:-5] + ".html"
        for text in json.load(open(f, encoding="utf-8")).values():
            text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()
            text = re.sub(r" ([.,:;?!“”)])", r"\1", text)
            for s in re.split(r"(?<=[.!?…])\s+(?=[A-ZČĆŠŽĐ„“])", text):
                yield page, s
    # данные в скриптах страниц: тезисы и имена карт идей, подписи калькуляторов
    for page, pairs in json.load(open("build/i18n/scripts.json", encoding="utf-8"))[lang].items():
        for pair in pairs if page.endswith(".html") else []:
            yield page, re.sub(r"<[^>]+>", " ", pair[1]).strip("'")
    ui = json.load(open("build/i18n/ui.json", encoding="utf-8"))[lang]
    for s in [ui["site_title"]] + list(ui["kinds"].values()):
        yield "index.html", s


def quote(s, rx):
    """Предложение с выделенным термином; длинное — урезанное вокруг него."""
    m = re.search(r"(?:%s)\w*" % rx, s)
    a, b = max(0, m.start() - 90), min(len(s), m.end() + 90)
    a = s.find(" ", a) + 1 if a else 0
    b = s.rfind(" ", 0, b) if b < len(s) else b
    b = max(b, m.end())
    out = "%s**%s**%s" % (s[a:m.start()], s[m.start():m.end()], s[m.end():b])
    return ("… " if a else "") + out + (" …" if b < len(s) else "")


def main():
    data, lost = json.load(open("build/i18n/terms.json", encoding="utf-8")), 0
    for lang, items in data.items():
        title, intro, cols = HEAD[lang]
        pool = list(sentences(lang))
        out, group = ["# " + title, "", intro], None
        for n, t in enumerate(items, 1):
            hits = [(p, s) for p, s in pool if re.search(t["find"], s)]
            if not hits:
                lost += 1
                print("  ! %s, №%d «%s»: в переводах больше не встречается" % (lang, n, t["term"]))
                where = "—"
            else:
                # лучше фраза из текста, чем заголовок
                p, s = next((h for h in hits if len(h[1]) > 60), hits[0])
                where = "%s ([%s](%s))" % (quote(s, t["find"]), p[:-5], core.url(lang, p))
            if t["group"] != group:
                group = t["group"]
                out += ["", "## " + group, "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            row = [str(n), "**%s**" % t["term"], t["ru"], where, t["question"], t["answer"]]
            out.append("| " + " | ".join(x.replace("|", "\\|") for x in row) + " |")
        open("build/i18n/terms-%s.md" % lang, "w", encoding="utf-8").write("\n".join(out) + "\n")
        print("terms-%s.md — %d, с ответом: %d" % (lang, len(items), sum(bool(t["answer"]) for t in items)))
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
