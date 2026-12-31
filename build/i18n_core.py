# -*- coding: utf-8 -*-
"""Разбор русской страницы на переводимые куски и сборка обратно (для build/make_i18n.py).

Кусок — текст одного абзаца, заголовка, подписи и т. п. вместе со строчной разметкой.
Теги с атрибутами заменены номерами (<1>…</1>), <em class="term"> — на <t>…</t>:
переводчику не нужно трогать адреса ссылок и стили.
"""
import html
import os
import re

INLINE = {"a", "em", "strong", "b", "i", "br", "sup", "sub", "span", "small", "time", "abbr", "wbr"}
CYR = re.compile("[А-Яа-яЁё]")
TOKEN = re.compile(r"(?s)<!--.*?-->|<(?:script|style)\b.*?</(?:script|style)>|</?[a-zA-Z][^>]*>|[^<]+")
ATTR = re.compile(r'(\s(?:alt|title|aria-label|data-label|placeholder)=")([^"]*)(")')


LANGS = ("en", "sr")          # порядок — как в переключателе
HREFLANG = {"ru": "ru", "en": "en", "sr": "sr-Latn"}
SITE = "https://morgunkonstantin.github.io/ecology-v2"


def langs_for(page):
    """На каких языках, кроме русского, есть эта страница."""
    return [l for l in LANGS if page == "index.html"
            or os.path.exists("build/i18n/%s/%s.json" % (l, page[:-5]))]


def kind_of(ui, page):
    """Подпись вида страницы: эссе, понятие, раздел, подраздел…"""
    if page.startswith("section-"):
        return ui["subsection_kind"] if page[8:-5] in ui["subsections"] else ui["section_kind"]
    return next((v for k, v in ui["kinds"].items() if page.startswith(k)), ui["about"])


LISTS = ("contents.html", "tree.html")  # переводы этих страниц собираются сами из готовых


def url(lang, page):
    return "%s/%s%s" % (SITE, "" if lang == "ru" else lang + "/", "" if page == "index.html" else page)


def alternates(page):
    """Полный взаимный набор hreflang; пусто, если переводов нет."""
    langs = langs_for(page)
    if not langs:
        return []
    out = [(HREFLANG[l], url(l, page)) for l in ["ru"] + langs]
    return out + [("x-default", url("en" if "en" in langs else "ru", page))]


def alternate_tags(page):
    return "".join('  <link rel="alternate" hreflang="%s" href="%s">\n' % a for a in alternates(page))


def switcher(lang, page, label):
    """Переключатель RU · EN · SR. Если перевода страницы нет — на главную этого языка."""
    have = ["ru"] + langs_for(page)
    names = {"ru": "Русский", "en": "English", "sr": "Srpski"}
    root = "" if lang == "ru" else "../"
    out = []
    for l in ("ru",) + LANGS:
        target = page if l in have else "index.html"
        href = target if l == lang else root + ("" if l == "ru" else l + "/") + target
        out.append('<a href="%s" lang="%s" hreflang="%s" title="%s"%s>%s</a>' % (
            href, HREFLANG[l], HREFLANG[l], names[l], ' aria-current="true"' if l == lang else "", l.upper()))
    return ('<!-- ECO:MANAGED:lang --><div class="g-lang" role="group" aria-label="%s">%s</div><!-- /ECO:MANAGED:lang -->'
            % (label, "".join(out)))


def close_tag(s, start, tag):
    depth = 0
    for m in re.finditer(r"<%s\b|</%s>" % (tag, tag), s[start:]):
        depth += -1 if m.group(0).startswith("</") else 1
        if depth == 0:
            return s.index(">", start + m.start()) + 1
    raise ValueError("не закрыт <%s>" % tag)


def cut(s, pattern):
    """Удалить все элементы, открывающий тег которых подходит под pattern."""
    while True:
        m = re.search(pattern, s)
        if not m:
            return s
        s = s[:m.start()] + s[close_tag(s, m.start(), m.group(1)):]


def drop_block(s, name):
    return re.sub(r"(?s)\s*<!-- ECO:MANAGED:%s -->.*?<!-- /ECO:MANAGED:%s -->" % (name, name), "", s)


def main_part(src):
    """Содержимое <main> без блоков, которые для перевода собираются заново."""
    i = src.index("<main")
    s = src[src.index(">", i) + 1:src.index("</main>")]
    for name in ("breadcrumb", "date", "biblink", "related-extra", "related", "placelink",
                 "mapref", "aboutmap", "secnav", "quiz", "fixnote"):
        s = drop_block(s, name)
    s = cut(s, r'<(section|div)\b[^>]*class="(?:related|rel|related-block)"')
    s = cut(s, r'<(p)\b[^>]*class="see-also"')
    # «О проекте»: входы для чтения и карта ресурса ведут на русские материалы
    s = cut(s, r'<(section)\b[^>]*class="section" id="(?:start|map)"')
    s = re.sub(r'(?s)<a\b[^>]*class="gterm"[^>]*>(.*?)</a>', r"\1", s)
    s = re.sub(r"<!--(?! /?ECO:MANAGED).*?-->", "", s, flags=re.S)
    return s


def tag_name(t):
    m = re.match(r"</?([a-zA-Z][\w-]*)", t)
    return m.group(1).lower() if m else ""


def shorten(run):
    """['текст', '<a href=…>', …] → строка с номерами и список настоящих тегов."""
    out, real, stack, n = [], {}, [], 0
    for t in run:
        if not t.startswith("<"):
            out.append(t)
            continue
        name = tag_name(t)
        if t.startswith("</"):
            short = stack.pop() if stack else name
            out.append("</%s>" % short)
            real["</%s>" % short] = t
        elif re.fullmatch(r"<\w+\s*/?>", t):
            out.append("<%s>" % name)
            if name not in ("br", "wbr"):
                stack.append(name)
        elif t == '<em class="term">':
            out.append("<t>")
            stack.append("t")
        else:
            n += 1
            out.append("<%d>" % n)
            real["<%d>" % n] = t
            if name not in ("br", "wbr"):
                stack.append(str(n))
    real["<t>"], real["</t>"] = '<em class="term">', "</em>"
    return re.sub(r"\s+", " ", "".join(out)).strip(), real


def walk(s, tr):
    """Пройти разметку; tr(кусок) возвращает перевод. Возвращает новую разметку."""
    out, run = [], []

    def flush():
        if not run:
            return
        raw = "".join(run)
        if CYR.search(re.sub(r"<[^>]+>", "", raw)):
            lead = re.match(r"\s*", raw).group(0)
            tail = re.search(r"\s*$", raw).group(0)
            short, real = shorten(run)
            new = tr(short)
            for k, v in real.items():
                new = new.replace(k, v)
            raw = lead + new + tail
        out.append(raw)
        run.clear()

    for t in TOKEN.findall(s):
        if t.startswith("<") and (t.startswith("<!--") or tag_name(t) not in INLINE):
            flush()
            out.append(ATTR.sub(lambda m: m.group(1) + (
                html.escape(html.unescape(tr(m.group(2))), quote=True)
                if CYR.search(m.group(2)) and "'+" not in m.group(2)  # склейка строк в скрипте: см. scripts.json
                else m.group(2))
                + m.group(3), t))
        else:
            run.append(t)
    flush()
    return "".join(out)


def segments(src, meta):
    seen = []

    def tr(x):
        if x not in seen:
            seen.append(x)
        return x
    for k in ("title", "description", "og_image_alt"):
        if meta.get(k):
            tr(meta[k])
    walk(main_part(src), tr)
    return seen
