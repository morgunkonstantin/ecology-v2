#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ЭкоСознание — статический индекс для поиска по сайту.

Собирает assets/search-index.json: по одной записи на материал,
с заголовком, рубрикой, разделом, описанием и сжатым текстом.
Поиск выполняется целиком в браузере, без сервера.

Запуск из корня сайта:   python3 build/make_search.py
"""
import json, os, re, glob
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
META = json.load(open("build/pages.json", encoding="utf-8"))

STOP = set("и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по "
           "только ее мне было вот от меня еще нет о из ему теперь когда даже ну вдруг ли если "
           "уже или ни быть был него до вас нибудь опять уж вам ведь там потом себя ничего ей "
           "может они тут где есть надо ней для мы тебя их чем была сам чтоб без будто чего раз "
           "тоже себе под будет ж тогда кто этот того потому этого какой совсем ним здесь этом "
           "один почти мой тем чтобы нее сейчас были куда зачем всех никогда можно при наконец "
           "два об другой хоть после над больше тот через эти нас про всего них какая много "
           "разве три эту моя впрочем хорошо свою этой перед иногда лучше чуть том нельзя такой "
           "им более всегда конечно всю между это то же как".split())


STOP_I18N = {
    "en": set("the and for that this with from are was were not but they have has had its their which who what when where "
              "how why can will would could than then there these those into out about more most one two all any some such "
              "only also over other been being you your our his her him she them his did does just very may might".split()),
    "sr": set("koji koja koje kako kada gde što šta ali ili nije nisu jeste biti bio bila bilo bili ako kao tako samo već "
              "još sve svi svaki ima nema može mogu treba ovo ova ovaj onaj ono ona one oni taj ta to te tog tom ga joj "
              "mu ih im se su sam smo ste na od do za iz sa po pri nego jer pa zato zbog između posle pre".split()),
}


def text_of(path):
    s = open(path, encoding="utf-8").read()
    i, j = s.find("<article"), s.rfind("</article>")
    if i < 0:
        i, j = s.find("<main"), s.rfind("</main>")
    body = s[i:j] if j > i else s
    m = re.search(r"window\.ARGMAP=\{.*?\nL:", s, re.S)
    if m:  # имена и тезисы карт идей лежат в скрипте
        body += " " + " ".join(re.findall(r"'([^'\n]{3,})'", m.group(0)))
    body = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", body, flags=re.S)
    body = re.sub(r'<section class="sources">.*?</section>', " ", body, flags=re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    return " ".join(body.split())


def build():
    docs = []
    for f in sorted(glob.glob("*.html")):
        m = META.get(f)
        if not m or m.get("noindex") or f in ("index.html", "contents.html", "map.html"):
            continue
        body = text_of(f)
        words = [w for w in re.findall(r"[а-яёa-z0-9-]{3,}", body.lower()) if w not in STOP]
        docs.append({
            "u": f,
            "t": m.get("title", f),
            "r": m.get("rubric") or ("Лаборатория" if f.startswith("lab-")
                                     else "Раздел" if f.startswith("section-")
                                     else "Эссе" if f.startswith("essay-") else "Страница"),
            "s": m.get("section_title", ""),
            "d": m.get("description", "")[:180],
            "w": " ".join(dict.fromkeys(words)),
        })
    save("assets/search-index.json", docs)
    ui = json.load(open("build/i18n/ui.json", encoding="utf-8"))
    for lang, stop in STOP_I18N.items():
        save("assets/search-index-%s.json" % lang, translated(lang, ui[lang], stop))


def translated(lang, ui, stop):
    """Индекс английской или сербской версии — из готовых страниц."""
    group = {p: g["title"] for g in ui["groups"] for p in g["pages"]}
    docs = []
    for f in sorted(glob.glob(lang + "/*.html")):
        page = os.path.basename(f)
        if page in ("index.html", "search.html"):
            continue
        tr = json.load(open("build/i18n/%s/%s.json" % (lang, page[:-5]), encoding="utf-8"))
        text = text_of(f)
        words = [w for w in re.findall(r"[^\W_][\w-]{2,}", unescape(text).lower()) if w not in stop]
        docs.append({
            "u": page,
            "t": tr[META[page]["title"]],
            "r": ui["section_kind"] if page.startswith("section-") else next((v for k, v in ui["kinds"].items() if page.startswith(k)), ui["about"]),
            "s": group.get(page, ""),
            "d": tr[META[page]["description"]],
            "w": " ".join(dict.fromkeys(words)),
        })
    return docs


def save(out, docs):
    json.dump(docs, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("%s: %d материалов, %.0f КБ"
          % (out, len(docs), os.path.getsize(out) / 1024))


if __name__ == "__main__":
    build()
