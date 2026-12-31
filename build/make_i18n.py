#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Английская и сербская версии: en/*.html и sr/*.html.

Страница собирается из русской: вёрстка, стили и картинки берутся из неё,
а тексты — из build/i18n/<язык>/<страница>.json («русский кусок»: «перевод»).
Если русский текст изменился и перевода куска нет, страница не пересобирается
(остаётся прежняя), а скрипт называет, что нужно допереводить.

Заодно ставит переключатель RU · EN · SR в шапку русских страниц.
Запускать после make_nav.py и patch_pages.py. Запуск из корня сайта:
    python3 build/make_i18n.py
"""
import glob
import json
import os
import re
import sys
import unicodedata
from html import escape, unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "build"))
import i18n_core as core  # noqa: E402
import make_biblio as mb  # noqa: E402
from patch_pages import CSS_V, FONTS, JS_V  # noqa: E402

META = json.load(open("build/pages.json", encoding="utf-8"))
SCRIPTS = json.load(open("build/i18n/scripts.json", encoding="utf-8"))
UI = json.load(open("build/i18n/ui.json", encoding="utf-8"))
SOLAR = json.load(open("build/i18n/solar.json", encoding="utf-8"))
RU_LABEL = "Язык сайта"


def e(t):
    return escape(t, quote=True)


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def own_pages(lang):
    """Страницы вне групп текстов: разделы, подразделы, «О проекте», поиск, указатель, дерево, карта связей."""
    return ["section-%s.html" % n for n in [*UI[lang]["sections"], *UI[lang]["subsections"]]] + [
        "about.html", "search.html", "map.html", *core.LISTS]


def pages_of(lang):
    order = [p for g in UI[lang]["groups"] for p in g["pages"]]
    have = [os.path.basename(p)[:-5] + ".html" for p in glob.glob("build/i18n/%s/*.json" % lang)]
    missing = sorted(set(have) - set(order) - set(own_pages(lang)))
    if missing:
        print("  ! %s: нет ни в одной группе ui.json: %s" % (lang, ", ".join(missing)))
    return [p for p in order if p in have] + missing


def load(lang, page):
    return json.load(open("build/i18n/%s/%s.json" % (lang, page[:-5]), encoding="utf-8"))


def relink(s, lang, page):
    """Пути к файлам — на уровень выше; ссылки на страницы — на перевод, если он есть."""
    s = re.sub(r'(?<=[\s",])assets/', "../assets/", s)

    def link(m):
        target, frag = m.group(1), m.group(2) or ""
        if lang in core.langs_for(target):
            return 'href="%s%s"' % (target, frag)
        return 'href="../%s%s" hreflang="ru"' % (target, frag)
    return re.sub(r'href="([\w-]+\.html)(#[^"]*)?"', link, s)


def head(lang, page, title, desc, og_alt, styles):
    ui, info = UI[lang], META[page]
    url = core.url(lang, page)
    home = core.url(lang, "index.html")
    og = "%s/%s" % (core.SITE, info.get("og_image", "assets/og-image.png"))
    full = ui["site_title"] if page == "index.html" else "%s — %s" % (title, ui["site"])
    org = {"@type": "Organization", "name": ui["site"], "url": home}
    ld = {"@context": "https://schema.org",
          "@type": {"article": "Article", "home": "WebSite"}.get(info["kind"], "WebPage"),
          "name": title, "headline": title, "description": desc, "inLanguage": core.HREFLANG[lang],
          "url": url, "publisher": org, "image": og}
    if info["kind"] == "article":
        ld["author"] = org
        ld["translationOfWork"] = {"@type": "Article", "url": core.url("ru", page), "inLanguage": "ru"}
        if info.get("date"):
            ld["datePublished"] = info["date"]
    extra = ""
    if page != "index.html":
        ld["isPartOf"] = {"@type": "WebSite", "name": ui["site"], "url": home}
        extra = '  <script type="application/ld+json">%s</script>\n' % dump(
            {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": ui["home"], "item": home},
                {"@type": "ListItem", "position": 2, "name": title, "item": url}]})
    return """<!DOCTYPE html>
<!-- Собрано build/make_i18n.py из ../{page} — руками не править -->
<html lang="{lang}" class="no-js">
<head>
<script>document.documentElement.classList.replace('no-js','js');</script>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{full}</title>
  <meta name="description" content="{desc}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{url}">
{alts}  <meta property="og:type" content="{ogtype}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:locale" content="{locale}">
  <meta property="og:url" content="{url}">
  <meta property="og:site_name" content="{site}">
  <meta property="og:image" content="{og}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{og_alt}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#faf6ef">
  <meta name="color-scheme" content="light">
  <link rel="icon" href="../favicon.ico" sizes="any">
  <link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="{fonts}" rel="stylesheet">
  <link rel="stylesheet" href="../assets/base.css">
{styles}
  <link rel="stylesheet" href="../assets/site.css?v={css}">
  <script type="application/ld+json">{ld}</script>
{extra}</head>
""".format(page=page, lang=core.HREFLANG[lang], full=e(full), desc=e(desc), url=url,
           alts=core.alternate_tags(page), ogtype="article" if info["kind"] == "article" else "website",
           title=e(title), locale=ui["locale"], site=ui["site"], og=og, og_alt=e(og_alt),
           fonts=FONTS, styles=styles, css=CSS_V, ld=dump(ld), extra=extra)


def group_id(n):
    return "texts" if n == 0 else "texts-%d" % (n + 1)


def chrome(lang, page, ru_src):
    """Шапка и подвал: знак, меню «Разделы» и значки — из русской страницы."""
    ui = UI[lang]
    logo = re.search(r'(?s)<a href="index\.html" class="g-logo">\s*(<svg.*?</svg>)', ru_src).group(1)
    flogo = re.search(r'(?s)class="gf-logo">\s*(<svg.*?</svg>)', ru_src).group(1)
    theme = re.search(r'(?s)<button class="g-theme".*?</button>', ru_src).group(0)
    theme = theme.replace("Тёмная тема", ui["dark"])
    text = "%s<em>%s</em>" % tuple(ui["logo"])

    def named(rx):
        """Кусок русской страницы со ссылками на разделы, подписи — на языке страницы."""
        block = re.search(rx, ru_src).group(1)
        block = re.sub(r'(?s)(<a href="section-([a-z-]+)\.html".*?-name">)[^<]*',
                       lambda m: m.group(1) + e(ui["sections"][m.group(2)]), block)
        assert not core.CYR.search(block), "русский текст в меню: " + rx
        return block
    dropdown = named(r'(?s)(<div class="g-dropdown">.*?</a>\s*</div>)')
    chevron = re.search(r'(?s)<svg class="g-chevron".*?</svg>', ru_src).group(0)
    grid = named(r'(?s)(<div class="g-ov-grid">.*?</a>\s*</div>)')
    top = """<body>
<a class="skip-link" href="#content">{skip}</a>
<div class="g-nav-wrap" id="gNavWrap" role="banner">
  <script>try{{if(localStorage.getItem("eco-theme")==="dark")document.documentElement.setAttribute("data-theme","dark")}}catch(e){{}}</script>
  <div class="g-nav" role="navigation" aria-label="{menu}">
    <a href="index.html" class="g-logo">
      {logo}
      <span class="g-logo-text">{text}</span>
    </a>
    <ul class="g-links">
      <li>
        <button class="g-drop-btn" aria-expanded="false">
          {sections}
          {chevron}
        </button>
        {dropdown}
      </li>
      <li><a href="index.html#texts">{texts}</a></li>
      <li><a href="about.html">{about}</a></li>
      <li><a href="search.html">{search}</a></li>
    </ul>
    {switch}
    {theme}
    <button class="g-burger" id="gBurger" aria-label="{burger}"><span></span><span></span><span></span></button>
  </div>
</div>
<div class="g-overlay" id="gOverlay">
  <div class="g-ov-section">
    <div class="g-ov-label">{sections}</div>
    {grid}
  </div>
  <div class="g-ov-section">
    <div class="g-ov-label">{nav}</div>
    <div class="g-ov-simple-links">
    <a href="index.html" class="g-ov-simple-link">{home}</a>
    <a href="index.html#texts" class="g-ov-simple-link">{texts}</a>
{links}
    <a href="about.html" class="g-ov-simple-link">{about}</a>
    </div>
  </div>
</div>
""".format(skip=ui["skip"], menu=ui["menu"], logo=logo, text=text, texts=ui["texts"], about=ui["about"],
           switch=core.switcher(lang, page, ui["language"]), theme=theme, burger=ui["burger"], home=ui["home"],
           search=ui["search"], sections=ui["sections_title"], chevron=chevron, dropdown=dropdown, grid=grid, nav=ui["nav"],
           links="\n".join('    <a href="%s" class="g-ov-simple-link">%s</a>' % (p, e(label)) for p, label in (
               ("revisions.html", short(lang, "revisions.html")), ("search.html", ui["search"]),
               ("map.html", ui["lists"]["map"]), ("contents.html", ui["lists"]["contents"]), ("tree.html", ui["lists"]["tree"]),
               ("paths.html", short(lang, "paths.html")), ("thinkers.html", short(lang, "thinkers.html")))))
    sections = named(r'(?s)<div class="gf-sections">(.*?</a>)\s*</div>')
    nav = "".join('\n          <a href="%s" class="gf-nav-link">%s</a>' % (p, e(label)) for p, label in (
        [("index.html", ui["home"]), ("index.html#texts", ui["texts"])]
        + [(p, short(lang, p)) for p in ("paths.html", "calc.html")]
        + [("bibliography.html", ui["biblio"]["title"]), ("tree.html", ui["lists"]["tree"]), ("thinkers.html", short(lang, "thinkers.html")),
           ("search.html", ui["search"]), ("method.html", short(lang, "method.html")), ("about.html", ui["about"]),
           ("glossary.html", short(lang, "glossary.html"))]))
    foot = """
<footer class="gf">
  <div class="gf-top">
    <div class="gf-brand">
      <a href="index.html" class="gf-logo">{flogo}<span class="gf-logo-text">{text}</span></a>
      <p class="gf-tagline">{tagline}</p>
    </div>
    <div class="gf-cols">
      <div>
        <div class="gf-col-title">{sections_title}</div>
        <div class="gf-sections">{sections}
        </div>
      </div>
      <div>
        <div class="gf-col-title">{nav_title}</div>
        <nav class="gf-nav-links">{nav}
          <a href="../index.html" class="gf-nav-link" hreflang="ru">{full_ru}</a>
        </nav>
      </div>
    </div>
  </div>
  <div class="gf-bottom">
    <span class="gf-copy">© 2026 {site}</span>
    <div class="gf-bottom-links">
      <a href="about.html">{about}</a>
      <a href="glossary.html">{glossary}</a>
    </div>
  </div>
</footer>
<script src="../assets/global.js?v={js}" defer></script>
</body>
</html>
""".format(flogo=flogo, text=text, tagline=ui["tagline"], sections_title=ui["sections_title"], sections=sections,
           nav_title=ui["nav"], nav=nav, full_ru=ui["full_ru"], site=ui["site"], about=ui["about"],
           glossary=e(short(lang, "glossary.html")), js=JS_V)
    return top, foot


def short(lang, page):
    """Название для подвала: до двоеточия, если дальше идёт подзаголовок."""
    t = load(lang, page)[META[page]["title"]]
    return UI[lang]["short"].get(page, t.split(":")[0])


def card(lang, page, with_desc=False):
    tr, info = load(lang, page), META[page]
    kind = core.kind_of(UI[lang], page)
    img = info.get("og_image", "").replace("-og.jpg", "-thumb.webp")
    pic = ('<img class="card-thumb" src="../%s" width="640" height="360" alt="" loading="lazy" decoding="async">' % img
           if img and os.path.exists(img) else "")
    desc = '<p class="tr-card-desc">%s</p>' % e(tr[info["description"]]) if with_desc else ""
    return ('<a href="%s" class="related-card">%s<div class="related-card-kind">%s</div>'
            '<div class="related-card-title">%s</div>%s</a>'
            % (page, pic, kind, e(tr[info["title"]]), desc))


def related(lang, page):
    """Три соседа: сначала из той же группы, затем из остальных. У рубрики — её разборы."""
    if page == "revisions.html":
        cases = [p for p in pages_of(lang) if p.startswith("revision-")]
        return ('<section class="related"><div class="related-inner"><div class="related-label">%s</div>'
                '<div class="related-grid">%s</div></div></section>'
                % (UI[lang]["cases"], "".join(card(lang, p) for p in cases)))
    if page.startswith("section-"):  # у подраздела — те же соседи, что на русской странице
        block = re.search(r'(?s)<!-- ECO:MANAGED:related -->(.*?)<!-- /ECO:MANAGED:related -->',
                          open(page, encoding="utf-8").read())
        pick = [p for p in re.findall(r'href="([\w-]+\.html)"', block.group(1)) if lang in core.langs_for(p)] if block else []
        return ('<section class="related"><div class="related-inner"><div class="related-label">%s</div>'
                '<div class="related-grid">%s</div></div></section>'
                % (UI[lang]["read_on"], "".join(card(lang, p) for p in pick))) if pick else ""
    groups = [[p for p in g["pages"]] for g in UI[lang]["groups"]]
    own = next((g for g in groups if page in g), [])
    i = own.index(page) if page in own else 0
    near = own[i + 1:] + own[:i]
    rest = [p for p in pages_of(lang) if p not in own]
    pick = [p for p in near + rest if p != page and lang in core.langs_for(p)][:3]
    return ('<section class="related"><div class="related-inner"><div class="related-label">%s</div>'
            '<div class="related-grid">%s</div></div></section>'
            % (UI[lang]["read_on"], "".join(card(lang, p) for p in pick)))


def styles_of(lang, src):
    css = "\n".join(re.findall(r"(?s)<style.*?</style>", src[:src.index("</head>")]))
    # подпись врезки задана прямо в стилях: content:'Идея'
    css = css.replace("content:'Идея'", "content:'%s'" % UI[lang]["idea"])
    for ru, tr in UI[lang]["css"].items():
        css = re.sub(r"(content: ?)'%s'" % ru, lambda m: "%s'%s'" % (m.group(1), tr), css)
    return css


def translate_scripts(lang, page, tr, body, styles):
    """Подписи внутри скриптов страницы: замены из build/i18n/scripts.json, данные карты мест — из перевода."""
    m = re.search(r"window\.PLACES=(\{.*?\});", body, re.S)
    if m:
        bare = {re.sub(r"</?\d+>", "", k): re.sub(r"</?\d+>", "", v) for k, v in tr.items()}
        data = json.loads(m.group(1))
        for p in data.values():
            for key in "nrtk":
                p[key] = bare[p[key]]
        body = (body[:m.start(1)] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + body[m.end(1):])
    m = re.search(r"window\.ARGMAP_READ=(\{.*?\});", body, re.S)
    if m:  # «Читать на сайте»: заголовки берутся из переводов самих материалов
        data = json.loads(m.group(1))
        for links in data.values():
            for x in links:
                x[1] = load(lang, x[0])[META[x[0]]["title"]]
        body = body[:m.start(1)] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + body[m.end(1):]
    if "assets/argmap.js" in body:  # подписи интерфейса карты
        ui = json.dumps(SCRIPTS[lang]["argmap"], ensure_ascii=False)
        body = body.replace('<script src="assets/argmap.js">',
                            "<script>window.ARGMAP_UI=%s;</script>\n<script src=\"assets/argmap.js\">" % ui, 1)
    for ru, new in SCRIPTS[lang].get(page, []):
        if ru not in body and ru not in styles:
            print("  ! %s/%s: в скрипте нет «%s»" % (lang, page, ru[:60]))
        body, styles = body.replace(ru, new), styles.replace(ru, new)
    if page in SCRIPTS[lang]:
        for block in re.findall(r"(?s)<script(?![^>]*ld\+json).*?</script>", body):
            if "window.ARGMAP_UI" in block:  # ключи там русские
                continue
            for x in re.findall(r"[^'\"<>]*[А-Яа-яЁё][^'\"<>]*", re.sub(r"/\*.*?\*/", "", block, flags=re.S)):
                print("  ! %s/%s: в скрипте остался русский текст: %s" % (lang, page, x[:80]))
    return body, styles


def localize_solar(lang, body):
    """Солнечный калькулятор: города, деньги и сетевые выбросы читателя — из build/i18n/solar.json."""
    d = SOLAR[lang]

    def swap(rx, new):
        nonlocal body
        body, n = re.subn(rx, lambda m: new, body, flags=re.S)
        if n != 1:
            print("  ! %s/calc.html: солнечный калькулятор, замен %d: %s" % (lang, n, rx[:50]))
    options = "".join('\n          <option value="%s|%s"%s>%s: %s%s</option>' % (
        y, ",".join(map(str, months)), " selected" if name == d["selected"] else "", e(name),
        str(y).replace(".", d["sep"]), d["day"] if n == 0 else "") for n, (name, y, months) in enumerate(d["cities"]))
    swap(r'(?<=<select id="s_city")[^>]*>.*?</select>', re.search(r'<select id="s_city"([^>]*>)', body).group(1)
         + options + "\n        </select>")
    for key in ("price", "tariff", "sell"):
        swap(r'<input id="s_%s"[^>]*>' % key,
             '<input id="s_%s" type="number" min="%s" max="%s" step="%s" value="%s">' % (
                 key, d[key][1], d[key][2], d[key][3], d[key][0]))
    swap(r"co2=yr\*0\.4/1000", "co2=yr*%s/1000" % d["co2"])
    if lang == "en":  # в английском знак валюты стоит перед числом
        body, n = re.subn(r"(fmt\([^()]*\))\+' ₽'", r"'₽'+\1", body)
        if n != 2:
            print("  ! en/calc.html: знак валюты переставлен %d раз вместо 2" % n)
    return body.replace("₽", d["currency"])


def count_of(lang, n):
    """«9 texts», «2 teksta»: форма слова по числу."""
    k = 2 if 11 <= n % 100 <= 14 else 0 if n % 10 == 1 else 1 if 2 <= n % 10 <= 4 else 2
    return UI[lang]["lists"]["count"][(0 if n == 1 else 2) if lang == "en" else k] % n


def cut_desc(d, n=147):
    return d if len(d) <= n + 3 else d[:n].rsplit(" ", 1)[0] + "…"


def name_desc(lang, page):
    """(название, описание) на языке; у самих списков — из ui.json, их переводы ещё собираются."""
    info = META[page]
    if page in core.LISTS:
        lists = UI[lang]["lists"]
        return lists[page[:-5]], next(v for k, v in lists["text"].items() if info["description"].startswith(k))
    t = load(lang, page)
    return t[info["title"]], t[info["description"]]


def contents_src(lang, src):
    """Указатель: без страниц, которых нет на этом языке; порядок — по алфавиту языка."""
    def grid(m):
        items = [(p, x) for x, p in re.findall(r'(?s)(\s*<a class="idx-item" href="([\w-]+\.html)">.*?</a>)', m.group(2))
                 if lang in core.langs_for(p)]
        if not any(p == "about.html" for p, _ in items):  # подразделы и служебные страницы — в своём порядке
            items.sort(key=lambda i: (not i[0].startswith(("section-", "revisions")), alpha(lang, name_desc(lang, i[0])[0])[1]))
        return m.group(1) + "".join(x for _, x in items) + m.group(3)
    src = re.sub(r'(?s)(<div class="idx-list">)(.*?)(\s*</div>\s*(?=</section>|</div>|<div class="idx-sub">))', grid, src)

    def recount(m):
        return re.sub(r'(<div class="idx-count">)[^<]*', lambda c: "%s%d" % (c.group(1), m.group(0).count('class="idx-item"')), m.group(0))
    return re.sub(r'(?s)<section class="idx-group">.*?</section>', recount, src)


def tree_src(lang, src):
    """Дерево: данные ветвей с названиями и описаниями из готовых переводов."""
    ui = UI[lang]
    sec = {META["section-%s.html" % k]["title"]: v for k, v in ui["sections"].items()}
    sec.update({"Вне разделов": ui["lists"]["outside"], "": ""})
    sec.update({k: ui["labels"][k] for k in ("Компост", "Строительство", "Ревизия")})
    kinds = ui["kinds"]
    rub = {"Эссе": kinds["essay-"], "Лаборатория": kinds["lab-"], "Биография вещи": kinds["thing-"],
           "Одно число": kinds["number-"], "Одно место во времени": kinds["place-"], "Понятие": kinds["term-"],
           "Что не подтвердилось": kinds["revision-"], "Раздел": ui["section_kind"], "Служебное": ui["about"]}
    m = re.search(r"var DATA = (\{.*?\});\n", src)
    data = json.loads(m.group(1))

    def leaves(items):
        out = []
        for i in items:
            if lang not in core.langs_for(i["u"]):
                continue
            title, desc = name_desc(lang, i["u"])
            out.append(dict(i, t=title, d=cut_desc(desc), s=sec[i["s"]],
                            r=ui["subsection_kind"] if i["u"][8:-5] in ui["subsections"] else rub[i["r"]]))
        return out
    for mode, names in (("sec", sec), ("rub", rub)):
        for g in data[mode]:
            for x in [g] + g.get("sub", []):
                x["n"], x["c"] = names[x["n"]], leaves(x["c"])
    data["total"] = len({i["u"] for g in data["rub"] for i in g["c"]})
    src = src[:m.start(1)] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + src[m.end(1):]
    return re.sub(r'(<span class="tr-note">)[^<]*', lambda c: "%s%d" % (c.group(1), data["total"]), src)


LIST_SRC = {"contents.html": contents_src, "tree.html": tree_src}


def list_stub(lang, page):
    """Перевод указателя и дерева: названия и описания берутся из переводов самих страниц."""
    ui, tr, known = UI[lang], {}, {}
    for p, info in META.items():
        if lang in core.langs_for(p) and p != "index.html":
            known[info["title"]], desc = name_desc(lang, p)
            known[cut_desc(info["description"])] = known[info["description"]] = cut_desc(desc)
    names = {META["section-%s.html" % k]["title"]: v for k, v in ui["sections"].items()}
    names.update({k: ui["labels"][k] for k in ("Компост", "Строительство")})
    static = ui["lists"]["text"]
    for x in core.segments(LIST_SRC[page](lang, open(page, encoding="utf-8").read()), META[page]):
        bare = re.sub(r"<[^>]+>", "", x)
        head = re.match(r"<1>(.*?)</1> <em>раздел</em>$", x)
        new = (static.get(x) or known.get(unescape(x)) or next((v for k, v in static.items() if x.startswith(k)), None)
               or (head and "<1>%s</1> <em>%s</em>" % (names[head.group(1)], ui["lists"]["section"])))
        if not new and bare.lstrip("↳ ") in names:
            new = x.replace(bare.lstrip("↳ "), names[bare.lstrip("↳ ")])
        if new:
            tr[x] = new
        else:
            print("  ! %s/%s: нет перевода для «%s»" % (lang, page, x[:80]))
    write("build/i18n/%s/%s.json" % (lang, page[:-5]), json.dumps(tr, ensure_ascii=False, indent=1) + "\n")


def build_page(lang, page):
    src = open(page, encoding="utf-8").read()
    if page in LIST_SRC:
        src = LIST_SRC[page](lang, src)
        src = re.sub(r'(<(?:div class="idx-count"|span class="tr-note")>)(\d+)', lambda m: m.group(1) + count_of(lang, int(m.group(2))), src)
    tr, ui, info = load(lang, page), UI[lang], META[page]
    missing = [x for x in core.segments(src, info) if x not in tr]
    if missing:
        print("  ! %s/%s не пересобрана, нет перевода (%d): %s"
              % (lang, page, len(missing), "; ".join(m[:60] for m in missing[:3])))
        return False
    title = tr[info["title"]]
    # подпись окна галереи задана внутри скрипта страницы
    src = src.replace('"aria-label","Просмотр фотографии"', '"aria-label","%s"' % ui["photo"])
    # короткие подписи, которые не попадают в куски: aria-label значков без текста и content в стилях
    for ru, new in ui["small"].items():
        src = src.replace('role="img" aria-label="%s"' % ru, 'role="img" aria-label="%s"' % new)
        src = src.replace('content:"%s"' % ru, 'content:"%s"' % new)
    body = core.walk(core.main_part(src), lambda x: tr[x])
    styles = styles_of(lang, src)
    # свои листы стилей страницы (у карт — assets/argmap.css)
    for css in re.findall(r'<link rel="stylesheet" href="(assets/(?!base\.|site\.)[^"]+)">', src):
        styles += '\n  <link rel="stylesheet" href="../%s">' % css
    body, styles = translate_scripts(lang, page, tr, body, styles)
    i = body.find('<ol class="src-list"')
    if i >= 0:
        i = body.index("</ol>", i) + 5
        body = (body[:i] + '\n<p class="src-all"><a href="bibliography.html">%s</a></p>' % e(ui["biblio"]["all"]) + body[i:])
    if page == "calc.html":
        body = localize_solar(lang, body)
    body = relink(body, lang, page)
    if lang == "en":  # десятичный знак в подписях диаграмм
        # Десятичные запятые в видимом тексте (не в разметке и стилях); 1,000 — тысячи, их не трогаем
        body = ''.join(
            p if p.startswith('<') else
            re.sub(r'(?<![\d,.])(\d{1,3}),(?!\d{3}(?!\d))(\d+)', r'\1.\2', p)
            for p in re.split(r'(<script.*?</script>|<style.*?</style>|<[^>]+>)', body, flags=re.S))
    top, foot = chrome(lang, page, src)
    parent = ui["subsections"].get(page[8:-5]) if page.startswith("section-") else None
    up = ('<a href="section-%s.html">%s</a> <span class="bc-sep">→</span> ' % (parent, e(ui["sections"][parent]))
          if parent else "")
    crumb = ('<nav class="breadcrumb" aria-label="%s"><a href="index.html">%s</a> <span class="bc-sep">→</span> %s'
             '<span class="bc-current">%s</span></nav>' % (ui["crumbs"], ui["home"], up, e(title)))
    tail = related(lang, page) if info["kind"] == "article" or page == "revisions.html" or parent else ""
    out = (head(lang, page, title, tr[info["description"]],
                tr.get(info.get("og_image_alt"), ui["site_title"]), styles)
           + top + '<main id="content" tabindex="-1">\n' + crumb + body + tail + "\n</main>" + foot)
    write("%s/%s" % (lang, page), out)
    return True


def plain(t):
    """Буквы без знаков: Čapek → Capek (đ и ł не раскладываются, их меняем сами)."""
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))
    return t.replace("đ", "d").replace("Đ", "D").replace("ł", "l").replace("Ł", "L").replace("ø", "o").replace("Ø", "O")


def alpha(lang, text):
    """(буква указателя, ключ сортировки): в сербском č, ć, đ, š, ž — отдельные буквы."""
    text = re.sub(r"^\W+", "", text)
    own = "ČĆĐŠŽ" if lang == "sr" else ""
    order = "ABCČĆDĐEFGHIJKLMNOPQRSŠTUVWXYZŽ"
    letters = [c if c in own else plain(c) for c in unicodedata.normalize("NFC", text).upper()]
    first = letters[0] if letters and letters[0] in order else "#"
    return first, [(1, order.index(c)) if c in order else (0, ord(c[:1] or " ")) for c in letters]


def biblio_stub(lang):
    """Название и описание библиографии; ключ-описание меняется вместе с числом источников."""
    info, b = META["bibliography.html"], UI[lang]["biblio"]
    write("build/i18n/%s/bibliography.json" % lang,
          json.dumps({info["title"]: b["title"], info["description"]: b["desc"]}, ensure_ascii=False, indent=1) + "\n")


def build_biblio(lang):
    """Библиография собирается из списков источников уже готовых страниц этого языка."""
    b, entries = UI[lang]["biblio"], {}
    for page in pages_of(lang):
        if page == "bibliography.html":
            continue
        s = open("%s/%s" % (lang, page), encoding="utf-8").read()
        for ol in re.findall(r'(?s)<ol class="src-list"[^>]*>(.*?)</ol>', s):
            for li in re.findall(r"(?s)<li[^>]*>(.*?)</li>", ol):
                author, rest = mb.split_author(li)
                x = entries.setdefault(mb.dedupe_key(author, rest), {"author": author, "rest": rest, "pages": []})
                if page not in x["pages"]:
                    x["pages"].append(page)
    groups = {}
    for x in entries.values():
        letter, key = alpha(lang, (x["author"] or "") + " " + mb.txt(x["rest"]))
        groups.setdefault(letter, []).append((key, x))
    order = sorted(groups, key=lambda c: (c == "#", alpha(lang, c)[1]))
    total, texts = len(entries), len({p for x in entries.values() for p in x["pages"]})
    out = ['\n<section class="bb-hero">\n  <div class="bb-tag">%s</div>\n  <h1>%s</h1>\n  <p class="bb-lead">%s</p>\n</section>\n'
           % (b["tag"], b["h1"], b["lead"] % (total, texts)),
           '<div class="bb-tools">\n  <input id="bbQ" type="search" placeholder="%s" aria-label="%s">\n'
           '  <span class="bb-count" id="bbCount" aria-live="polite">%s</span>\n</div>\n'
           % (b["placeholder"], b["label"], b["total"] + str(total)),
           '<nav class="bb-abc" aria-label="%s">%s</nav>\n<div class="bb-body">\n'
           % (b["index"], "".join('<a href="#bb-%s">%s</a>' % ("num" if c == "#" else c, c) for c in order))]
    for c in order:
        cid = "num" if c == "#" else c
        out.append('  <section class="bb-group" aria-labelledby="bb-%s">\n    <h2 class="bb-letter" id="bb-%s">%s</h2>\n'
                   '    <ul class="bb-list">\n' % (cid, cid, c))
        for _, x in sorted(groups[c], key=lambda kx: kx[0]):
            author = ('<span class="src-a">%s</span>%s' % (e(x["author"]), "" if re.match(r"[.,;:)]", x["rest"]) else " ")
                      if x["author"] else "")
            where = " ".join('<a href="%s#src">%s</a>' % (p, e(load(lang, p)[META[p]["title"]])) for p in x["pages"])
            out.append('      <li class="bb-item">%s%s<span class="bb-where">%s %s</span></li>\n' % (author, x["rest"], b["where"], where))
        out.append("    </ul>\n  </section>\n")
    out.append('  <p class="bb-empty" id="bbEmpty">%s</p>\n</div>\n' % b["empty"])
    js = mb.JS
    for ru, new in (("'Найдено: '", b["found"]), ("' из '", b["of"]), ("'Всего источников: '", b["total"]),
                    (".replace(/ё/g,'е')", None)):
        assert ru in js, ru
        js = js.replace(ru, "'%s'" % new if new else ".normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').replace(/đ/g,'d')")
    top, foot = chrome(lang, "bibliography.html", open("bibliography.html", encoding="utf-8").read())
    crumb = ('<nav class="breadcrumb" aria-label="%s"><a href="index.html">%s</a> <span class="bc-sep">→</span> '
             '<span class="bc-current">%s</span></nav>' % (UI[lang]["crumbs"], UI[lang]["home"], b["title"]))
    write("%s/bibliography.html" % lang,
          head(lang, "bibliography.html", b["title"], b["desc"], UI[lang]["site_title"], mb.STYLE.strip())
          + top + '<main id="content" tabindex="-1">\n' + crumb + "".join(out) + js + "</main>" + foot)
    print("%s/bibliography.html: %d источников из %d материалов" % (lang, total, texts))
    return True


HOME_STYLE = """<style>
.tr-block{padding:4.5rem 4rem 0;scroll-margin-top:24px;}
.tr-block h2{font-family:'Cormorant Garamond',serif;font-size:clamp(1.8rem,3.4vw,2.5rem);font-weight:300;color:var(--ink);margin-bottom:.5rem;}
.tr-block .tr-sub{font-size:.95rem;line-height:1.7;color:var(--ink-light);max-width:620px;margin-bottom:1.8rem;}
.tr-card-desc{font-size:.86rem;line-height:1.65;color:var(--ink-light);margin-top:.6rem;}
.tr-groups{padding-bottom:5rem;}
.tr-block .related-grid{background:none;gap:1.2rem;}
@media(max-width:860px){.tr-block{padding:3.5rem 1.5rem 0;}.tr-groups{padding-bottom:4rem;}}
</style>"""


def cut_text(t, n):
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:—–.") + "…"


def kind_label(lang, text):
    """«Эссе · Здоровье · 15 мин», «Лаборатория №12 · 8 мин» → на языке страницы."""
    words = {**UI[lang]["index"], **UI[lang]["labels"]}

    def one(x):
        m = re.fullmatch(r"(\d+) мин", x)
        if m:
            return "%s %s" % (m.group(1), words["мин"])
        m = re.fullmatch(r"Лаборатория №(\d+)", x)
        if m:
            return words["Лаборатория №"] + m.group(1)
        return words[x]
    return " · ".join(one(x) for x in text.strip().split(" · "))


def home_cards(lang, block):
    """Карточки «Свежего» и сезонной подборки: заголовок и описание — из перевода самой страницы."""
    def one(m):
        a, page = m.group(0), m.group(1)
        tr, info, pre = load(lang, page), META[page], m.group(2)
        a = re.sub(r'(?s)(class="%s-kind">)(.*?)(</)' % pre, lambda x: x.group(1) + e(kind_label(lang, x.group(2))) + x.group(3), a)
        a = re.sub(r'(?s)(class="%s-name">).*?(</div>)' % pre, lambda x: x.group(1) + e(tr[info["title"]]) + x.group(2), a)
        a = re.sub(r'(?s)(class="%s-desc">).*?(</p>)' % pre,
                   lambda x: x.group(1) + e(cut_text(tr[info["description"]], 150)) + x.group(2), a)
        return re.sub(r'(class="fc-read">)([^<]*)', lambda x: x.group(1) + UI[lang]["index"][x.group(2).strip()], a)
    return re.sub(r'(?s)<a href="([\w-]+\.html)" class="(fc|ss)\b.*?</a>', one, block)


def home_block(lang, src, start):
    """Блок русской главной на другом языке."""
    i = src.index(start)
    block = home_cards(lang, src[i:core.close_tag(src, i, "section")])
    words = UI[lang]["index"]
    # в сетке разделов строчная ссылка «Читать →» склеивается с соседней карточкой: переводим по словам
    block = re.sub(r">([^<>]*[А-Яа-яЁё][^<>]*)<(?!/?em)",
                   lambda m: ">%s<" % words[m.group(1).strip()] if m.group(1).strip() in words else m.group(0), block)
    return core.walk(block, lambda x: words[x])


def build_home(lang):
    src = open("index.html", encoding="utf-8").read()
    h = UI[lang]["hero"]
    hero = re.search(r'(?s)<section class="hero home-hero".*?</section>', src).group(0)
    hero = re.sub(r' alt="[^"]*"', ' alt="%s"' % e(h["alt"]), hero)
    hero = re.sub(r'(?s)<div class="hero-content">.*</div>\s*</section>', lambda m: (
        '<div class="hero-content">\n    <div class="hero-sup">%s</div>\n    <h1>%s</h1>\n'
        '    <p class="hero-lead">%s</p>\n    <a href="#sections" class="hero-cta">%s →</a>\n  </div>\n</section>'
        % (h["sup"], h["h1"], h["lead"], h["cta"])), hero)
    season = re.search(r"(?s)<!-- ECO:MANAGED:season -->\s*(<style>.*?</style>).*?(<script>.*?</script>)", src)
    try:
        sections, latest, now, motto = (home_block(lang, src, x) for x in (
            '<section class="sections-block"', '<section class="fresh-block"',
            '<section class="ss-block"', '<section class="manifesto"'))
    except KeyError as x:
        print("  ! %s/index.html не пересобрана, нет перевода в ui.json: %s" % (lang, x))
        return False
    blocks = []
    for n, g in enumerate(UI[lang]["groups"]):
        cards = [card(lang, p, True) for p in g["pages"] if lang in core.langs_for(p)]
        blocks.append('<section class="tr-block"%s><div class="related-inner"><h2>%s</h2><p class="tr-sub">%s</p>'
                      '<div class="related-grid">%s</div></div></section>'
                      % (' id="%s"' % group_id(n), g["title"], g["sub"], "".join(cards)))
    top, foot = chrome(lang, "index.html", src)
    body = "\n\n".join([hero, sections, latest, season.group(1), now, season.group(2)]
                       + ['<div class="tr-groups">\n%s\n</div>' % "\n".join(blocks), motto])
    out = (head(lang, "index.html", UI[lang]["site"], h["desc"], h["alt"], styles_of(lang, src) + "\n" + HOME_STYLE)
           + top + '<main id="content" tabindex="-1">\n' + relink(body, lang, "index.html") + "\n</main>" + foot)
    write("%s/index.html" % lang, out)
    return True


def write(path, s):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != s:
        open(path, "w", encoding="utf-8").write(s)


def switch_ru():
    n = 0
    for f in sorted(glob.glob("*.html")):
        s = open(f, encoding="utf-8").read()
        new = re.sub(r"<!-- ECO:MANAGED:lang -->.*?<!-- /ECO:MANAGED:lang -->\n    ", "", s, flags=re.S)
        new = new.replace('<button class="g-theme"',
                          core.switcher("ru", f, RU_LABEL) + '\n    <button class="g-theme"', 1)
        if 'class="g-lang"' in new:
            n += 1
        if new != s:
            open(f, "w", encoding="utf-8").write(new)
    return n


if __name__ == "__main__":
    ok = True
    for lang in core.LANGS:
        biblio_stub(lang)
        for page in core.LISTS:
            if lang not in core.langs_for(page):
                write("build/i18n/%s/%s.json" % (lang, page[:-5]), "{}\n")
        for page in core.LISTS:
            list_stub(lang, page)
        done = [build_home(lang)] + [build_page(lang, p) for p in pages_of(lang) + own_pages(lang) if p != "bibliography.html"]
        done.append(build_biblio(lang))
        ok = ok and all(done)
        print("%s/: %d страниц" % (lang, sum(done)))
    print("переключатель языков на русских страницах: %d" % switch_ru())
    sys.exit(0 if ok else 1)
