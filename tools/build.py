#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static site builder for the bilingual static site template.

Reads site.json (languages and pages), page fragments from content/<lang>/
and shared strings from i18n/<lang>.json, then writes static HTML: the first
language goes to the repository root, other languages under their out
directory.  Python 3 standard library only; nothing needs to be installed.

Usage:  python3 tools/build.py
"""
import json
import os
import sys
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_JSON = os.path.join(ROOT, "site.json")


# ---------------------------------------------------------------------------
# 读取配置
# ---------------------------------------------------------------------------

def load_site():
    try:
        with open(SITE_JSON, "r", encoding="utf-8") as fh:
            site = json.load(fh)
    except OSError as exc:
        raise SystemExit("cannot read site.json: %s" % exc)
    except ValueError as exc:
        raise SystemExit("site.json is not valid JSON: %s" % exc)

    raw_langs = site.get("languages")
    if not isinstance(raw_langs, list) or not raw_langs:
        raise SystemExit("site.json: 'languages' must be a non-empty list")
    langs = []
    seen_codes = set()
    seen_outs = set()
    for idx, raw in enumerate(raw_langs):
        if not isinstance(raw, dict):
            raise SystemExit("site.json: language %d is not an object" % idx)
        code = raw.get("code")
        name = raw.get("name")
        out = raw.get("out", "")
        if not isinstance(code, str) or not code:
            raise SystemExit("site.json: language %d has no code" % idx)
        if not isinstance(name, str) or not name:
            raise SystemExit("site.json: language %s has no name" % code)
        if not isinstance(out, str):
            raise SystemExit("site.json: language %s has invalid out" % code)
        out = out.strip("/")
        if code in seen_codes:
            raise SystemExit("site.json: duplicate language code %r" % code)
        if out in seen_outs:
            raise SystemExit("site.json: duplicate language output directory %r" % out)
        seen_codes.add(code)
        seen_outs.add(out)
        depth = len([seg for seg in out.split("/") if seg]) if out else 0
        langs.append({"code": code, "name": name, "out": out, "root": "../" * depth})

    raw_pages = site.get("pages")
    if not isinstance(raw_pages, list) or not raw_pages:
        raise SystemExit("site.json: 'pages' must be a non-empty list")
    pages = []
    seen_pages = set()
    for idx, raw in enumerate(raw_pages):
        if isinstance(raw, str):
            raw = {"id": raw}
        if not isinstance(raw, dict):
            raise SystemExit("site.json: page %d is not an object" % idx)
        pid = raw.get("id")
        if (not isinstance(pid, str) or not pid or "/" in pid or "\\" in pid
                or pid.startswith(".")):
            raise SystemExit("site.json: page %d has invalid id %r" % (idx, pid))
        if pid in seen_pages:
            raise SystemExit("site.json: duplicate page id %r" % pid)
        seen_pages.add(pid)
        pages.append({"id": pid, "wide": bool(raw.get("wide", False))})

    return {"languages": langs, "pages": pages}


def load_i18n(code):
    path = os.path.join(ROOT, "i18n", code + ".json")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as exc:
        raise SystemExit("cannot read i18n/%s.json: %s" % (code, exc))
    except ValueError as exc:
        raise SystemExit("i18n/%s.json is not valid JSON: %s" % (code, exc))


def read_fragment(code, name):
    path = os.path.join(ROOT, "content", code, name + ".html")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().strip("\n")
    except OSError as exc:
        raise SystemExit("cannot read content/%s/%s.html: %s" % (code, name, exc))


# ---------------------------------------------------------------------------
# 页面骨架
# ---------------------------------------------------------------------------

def nav_href(lang, item):
    if "page" in item:
        return lang["root"] + item["page"] + ".html"
    href = item.get("href", "#")
    if href.startswith(("http://", "https://", "//", "#", "/", "mailto:")):
        return href
    return lang["root"] + href


def nav_html(lang, tr, active):
    items = tr.get("nav")
    if not isinstance(items, list):
        raise SystemExit("i18n/%s.json: 'nav' must be a list" % lang["code"])
    current = lang["root"] + active + ".html"
    out = []
    for idx, item in enumerate(items):
        if (not isinstance(item, dict) or not isinstance(item.get("title"), str)
                or ("page" not in item and "href" not in item)):
            raise SystemExit(
                "i18n/%s.json: nav item %d needs a title and a page or href"
                % (lang["code"], idx))
        href = nav_href(lang, item)
        is_active = item.get("page") == active or (
            item.get("page") is None and href == current)
        cls = ' class="active"' if is_active else ""
        out.append('    <li%s><a href="%s">%s</a></li>' % (
            cls, escape(href, quote=True), escape(item["title"])))
    return '<div id="mainnav">\n    <ul>\n%s\n    </ul>\n  </div>' % "\n".join(out)


def langbar_html(lang, tr, active, langs):
    if len(langs) <= 1:
        return ""
    parts = []
    for item in langs:
        if item["code"] == lang["code"]:
            parts.append("<strong>%s</strong>" % escape(item["name"]))
        else:
            href = "%s%s%s.html" % (
                lang["root"],
                item["out"] + "/" if item["out"] else "",
                active)
            parts.append('<a href="%s">%s</a>' % (
                escape(href, quote=True), escape(item["name"])))
    return '<div id="langbar">%s%s</div>' % (
        escape(tr.get("lang_label", "")), " | ".join(parts))


def sidebar_html(tr):
    cards = tr.get("sidebar") or []
    if not isinstance(cards, list):
        raise SystemExit("i18n/%s.json: 'sidebar' must be a list" % tr.get("html_lang", "?"))
    if not cards:
        return ""
    out = ['  <div id="sidebar">']
    for idx, card in enumerate(cards):
        if not isinstance(card, dict) or not isinstance(card.get("title"), str):
            raise SystemExit("sidebar card %d needs a title" % idx)
        html = card.get("html", "")
        if not isinstance(html, str):
            raise SystemExit("sidebar card %d has invalid html" % idx)
        out.append('<div class="sidebar-card">\n  <h3>%s</h3>\n  %s\n</div>' % (
            escape(card["title"]), html))
    out.append('  </div>')
    return "\n".join(out)


def page_html(lang, tr, page, body, langs, wide=False):
    root = lang["root"]
    html_lang = tr["html_lang"]
    site = tr["site_name"]
    titles = tr.get("titles")
    if not isinstance(titles, dict) or not isinstance(titles.get(page), str):
        raise SystemExit("i18n/%s.json: missing titles.%s" % (lang["code"], page))
    title = titles[page].replace("{site}", site)

    sidebar = sidebar_html(tr)
    if wide or not sidebar:
        main_inner = '  <div id="content" class="wide">\n%s\n  </div>' % body
    else:
        main_inner = '  <div id="content">\n%s\n  </div>\n%s' % (body, sidebar)

    footer = tr.get("footer", {})
    footer_html = {
        key: str(footer.get(key, "")).replace("{site}", escape(site))
        for key in ("copy", "disclaimer", "credit")
    }

    return """<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="icon" href="data:,">
  <link rel="stylesheet" href="{root}site.css" type="text/css">
</head>
<body>
<div id="container">
  <div id="masthead">
    <h1><a href="{root}index.html">{site}</a></h1>
    <span class="tagline">{tagline}</span>
    {langbar}
    <p class="desc">{desc}</p>
  </div>
  {nav}
  <div id="main">
{main_inner}
  </div>
  <div id="footer">
    <p>{copy}</p>
    <p>{disclaimer}</p>
    <p class="credit">{credit}</p>
  </div>
</div>
</body>
</html>
""".format(
        html_lang=html_lang, title=escape(title), root=root,
        langbar=langbar_html(lang, tr, page, langs),
        site=escape(site), tagline=escape(tr["tagline"]),
        desc=escape(tr["masthead_desc"]),
        nav=nav_html(lang, tr, page),
        main_inner=main_inner,
        copy=footer_html["copy"],
        disclaimer=footer_html["disclaimer"],
        credit=footer_html["credit"])


def notfound_html(langs, data):
    primary_code = "zh-CN" if "zh-CN" in data else langs[0]["code"]
    primary = data[primary_code]
    site = primary["site_name"]
    nf = primary.get("notfound", {})
    home = nf.get("home_href") or "/"
    other_home = nf.get("en_href") or (home.rstrip("/") + "/en/")

    def notfound_body(tr):
        return tr["notfound_body"].replace("{{home}}", home).replace("{{en_home}}", other_home)

    bodies = []
    for item in langs:
        tr = data[item["code"]]
        if "notfound_body" in tr:
            bodies.append(notfound_body(tr))
    joined = '\n  <hr style="border:0;border-top:1px solid #e0e0e0;margin:18px 0 4px 0;">\n  '.join(bodies)

    title = primary["titles"]["notfound"].replace("{site}", site)
    footer = primary.get("footer", {})
    credit = str(footer.get("credit", "")).replace("{site}", escape(site))

    return """<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    body {{ background: #eeeeee; color: #222222; font-family: Verdana, Arial, "Microsoft YaHei", sans-serif; font-size: 13px; line-height: 1.65; margin: 0; }}
    #box {{ width: 700px; max-width: 92%; margin: 48px auto; background: #ffffff; border: 1px solid #c9c9c9; border-top: 4px solid #3B5526; padding: 10px 22px 20px 22px; }}
    h1 {{ color: #3B5526; font-family: Georgia, "Times New Roman", serif; font-size: 26px; margin: 8px 0 4px 0; }}
    h1 a {{ color: #3B5526; text-decoration: none; }}
    h2 {{ color: #3B5526; font-family: Georgia, "Times New Roman", serif; font-size: 19px; border-bottom: 1px solid #d6e2cc; padding-bottom: 4px; margin-top: 18px; }}
    a {{ color: #2F5E1E; }}
    .tag {{ color: #556644; font-family: Georgia, "Times New Roman", serif; font-style: italic; margin-left: 10px; font-size: 13px; }}
  </style>
</head>
<body>
<div id="box">
  <h1><a href="{home}">{site}</a><span class="tag">{tagline}</span></h1>
  {bodies}
  <p style="color:#3B5526;font-size:12px;margin-top:14px;">{credit}</p>
</div>
</body>
</html>
""".format(
        html_lang=escape(primary.get("html_lang", "zh-CN")),
        title=escape(title),
        home=escape(home, quote=True),
        site=escape(site),
        tagline=escape(primary.get("tagline", "")),
        bodies=joined,
        credit=credit)


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def write_file(path, text):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main():
    site = load_site()
    langs = site["languages"]
    data = {}
    for lang in langs:
        code = lang["code"]
        tr = load_i18n(code)
        for key in ("site_name", "tagline", "masthead_desc"):
            if not isinstance(tr.get(key), str):
                raise SystemExit("i18n/%s.json: missing %s" % (code, key))
        data[code] = tr
        lang["tr"] = tr

    for lang in langs:
        code = lang["code"]
        tr = lang["tr"]
        outdir = os.path.join(ROOT, lang["out"]) if lang["out"] else ROOT
        for page in site["pages"]:
            pid = page["id"]
            body = read_fragment(code, pid)
            html = page_html(lang, tr, pid, body, langs, wide=page["wide"])
            path = os.path.join(outdir, pid + ".html")
            write_file(path, html)
            print("wrote", os.path.relpath(path, ROOT).replace(os.sep, "/"))

    for lang in langs:
        data[lang["code"]]["notfound_body"] = read_fragment(lang["code"], "404")
    write_file(os.path.join(ROOT, "404.html"), notfound_html(langs, data))
    print("wrote 404.html")
    print("done: %d pages per language, %d languages" % (len(site["pages"]), len(langs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
