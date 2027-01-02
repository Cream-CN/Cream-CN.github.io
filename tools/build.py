#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static site builder for the bilingual static site template.

Reads site.json (languages and pages), columns.json (columns and posts),
page fragments from content/<lang>/, post fragments from
content/<lang>/posts/<post-id>.html and shared strings from i18n/<lang>.json,
then writes static HTML.  Python 3 standard library only; nothing needs to be
installed.

Usage:  python3 tools/build.py
"""
import json
import os
import re
import sys
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_JSON = os.path.join(ROOT, "site.json")
COLUMNS_JSON = os.path.join(ROOT, "columns.json")
POST_ID_RE = re.compile(r"^0x[0-9a-fA-F]{8}$")

MATHJAX_HTML = r"""  <script>
    window.MathJax = {
      tex: {
        inlineMath: [['\\(', '\\)'], ['$', '$']],
        displayMath: [['\\[', '\\]']],
        processEscapes: true
      },
      options: {
        skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code'],
        ignoreHtmlClass: 'mathjax-ignore'
      }
    };
  </script>
  <script async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>"""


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
        langs.append({"code": code, "name": name, "out": out})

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

    return {
        "languages": langs,
        "pages": pages,
        "mathjax": bool(site.get("mathjax", False)),
    }


def load_i18n(code):
    path = os.path.join(ROOT, "i18n", code + ".json")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as exc:
        raise SystemExit("cannot read i18n/%s.json: %s" % (code, exc))
    except ValueError as exc:
        raise SystemExit("i18n/%s.json is not valid JSON: %s" % (code, exc))


def _check_localized(value, where):
    if isinstance(value, str):
        return
    if isinstance(value, dict) and value and all(isinstance(v, str) for v in value.values()):
        return
    raise SystemExit("%s must be a string or a non-empty language -> string object" % where)


def load_columns():
    try:
        with open(COLUMNS_JSON, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        raise SystemExit("cannot read columns.json: %s" % exc)
    except ValueError as exc:
        raise SystemExit("columns.json is not valid JSON: %s" % exc)

    raw_columns = data.get("columns")
    if not isinstance(raw_columns, list):
        raise SystemExit("columns.json: 'columns' must be a list")
    cols = []
    seen_cols = set()
    seen_posts = set()
    for idx, col in enumerate(raw_columns):
        if not isinstance(col, dict):
            raise SystemExit("columns.json: column %d is not an object" % idx)
        cid = col.get("id")
        if not isinstance(cid, str) or not re.match(r"^[A-Za-z0-9_-]+$", cid):
            raise SystemExit("columns.json: column %d has invalid id %r" % (idx, cid))
        if cid in seen_cols:
            raise SystemExit("columns.json: duplicate column id %r" % cid)
        seen_cols.add(cid)
        if "title" not in col:
            raise SystemExit("columns.json: column %s is missing title" % cid)
        _check_localized(col["title"], "columns.json: column %s title" % cid)
        if "description" in col:
            _check_localized(col["description"], "columns.json: column %s description" % cid)
        posts = col.get("posts", [])
        if not isinstance(posts, list):
            raise SystemExit("columns.json: column %s posts must be a list" % cid)
        for pidx, post in enumerate(posts):
            if not isinstance(post, dict):
                raise SystemExit("columns.json: %s post %d is not an object" % (cid, pidx))
            pid = post.get("id")
            if not isinstance(pid, str) or not POST_ID_RE.match(pid):
                raise SystemExit(
                    "columns.json: %s post %d id %r must match 0x + 8 hex digits"
                    % (cid, pidx, pid))
            if pid in seen_posts:
                raise SystemExit("columns.json: duplicate post id %r" % pid)
            seen_posts.add(pid)
            if "title" not in post:
                raise SystemExit("columns.json: post %s is missing title" % pid)
            _check_localized(post["title"], "columns.json: post %s title" % pid)
            if "summary" in post:
                _check_localized(post["summary"], "columns.json: post %s summary" % pid)
        cols.append(col)
    return cols


def read_fragment(code, name):
    path = os.path.join(ROOT, "content", code, name + ".html")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().strip("\n")
    except OSError as exc:
        raise SystemExit("cannot read content/%s/%s.html: %s" % (code, name, exc))


def read_post_fragment(code, post_id, default_code):
    candidates = [code] if code == default_code else [code, default_code]
    for lang_code in candidates:
        path = os.path.join(ROOT, "content", lang_code, "posts", post_id + ".html")
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                return fh.read().strip("\n")
    raise SystemExit(
        "cannot read content/%s/posts/%s.html (or the default language fallback)"
        % (code, post_id))


def pick_loc(value, code):
    if isinstance(value, dict):
        if code in value:
            return value[code]
        return next(iter(value.values())) if value else ""
    return "" if value is None else str(value)


def out_prefix(lang):
    return (lang["out"] + "/") if lang["out"] else ""


def root_prefix(rel_path):
    return "../" * rel_path.count("/")


def page_root(lang, rel_path):
    """Relative prefix from a language page (rel_path is language-relative)."""
    return root_prefix(out_prefix(lang) + rel_path)


# ---------------------------------------------------------------------------
# 页面骨架
# ---------------------------------------------------------------------------

def nav_href(lang, item, root):
    if "page" in item:
        return root + out_prefix(lang) + item["page"] + ".html"
    href = item.get("href", "#")
    if href.startswith(("http://", "https://", "//", "#", "/", "mailto:")):
        return href
    return root + href


def nav_html(lang, tr, active_page, rel_path):
    items = tr.get("nav")
    if not isinstance(items, list):
        raise SystemExit("i18n/%s.json: 'nav' must be a list" % lang["code"])
    root = page_root(lang, rel_path)
    out = []
    for idx, item in enumerate(items):
        if (not isinstance(item, dict) or not isinstance(item.get("title"), str)
                or ("page" not in item and "href" not in item)):
            raise SystemExit(
                "i18n/%s.json: nav item %d needs a title and a page or href"
                % (lang["code"], idx))
        href = nav_href(lang, item, root)
        is_active = active_page is not None and item.get("page") == active_page
        cls = ' class="active"' if is_active else ""
        out.append('    <li%s><a href="%s">%s</a></li>' % (
            cls, escape(href, quote=True), escape(item["title"])))
    return '<div id="mainnav">\n    <ul>\n%s\n    </ul>\n  </div>' % "\n".join(out)


def langbar_html(lang, tr, rel_path, langs):
    if len(langs) <= 1:
        return ""
    root = page_root(lang, rel_path)
    parts = []
    for item in langs:
        if item["code"] == lang["code"]:
            parts.append("<strong>%s</strong>" % escape(item["name"]))
        else:
            href = root + out_prefix(item) + rel_path
            parts.append('<a href="%s">%s</a>' % (
                escape(href, quote=True), escape(item["name"])))
    return '<div id="langbar">%s%s</div>' % (
        escape(tr.get("lang_label", "")), " | ".join(parts))


def sidebar_html(lang, tr):
    cards = tr.get("sidebar") or []
    if not isinstance(cards, list):
        raise SystemExit("i18n/%s.json: 'sidebar' must be a list" % lang["code"])
    if not cards:
        return ""
    out = ['  <div id="sidebar">']
    for idx, card in enumerate(cards):
        if not isinstance(card, dict) or not isinstance(card.get("title"), str):
            raise SystemExit("i18n/%s.json: sidebar card %d needs a title" % (lang["code"], idx))
        html = card.get("html", "")
        if not isinstance(html, str):
            raise SystemExit("i18n/%s.json: sidebar card %d has invalid html" % (lang["code"], idx))
        out.append('<div class="sidebar-card">\n  <h3>%s</h3>\n  %s\n</div>' % (
            escape(card["title"]), html))
    out.append('  </div>')
    return "\n".join(out)


def page_html(lang, tr, active_page, rel_path, body, title, langs,
              wide=False, mathjax=False, content_class=""):
    root = page_root(lang, rel_path)
    home_href = root + out_prefix(lang) + "index.html"
    site = tr["site_name"]

    sidebar = sidebar_html(lang, tr)
    content_cls = "wide" + ((" " + content_class) if content_class else "")
    if wide or not sidebar:
        main_inner = '  <div id="content" class="%s">\n%s\n  </div>' % (content_cls, body)
    else:
        main_inner = '  <div id="content">\n%s\n  </div>\n%s' % (body, sidebar)

    footer = tr.get("footer", {})
    footer_html = {
        key: str(footer.get(key, "")).replace("{site}", escape(site))
        for key in ("copy", "disclaimer", "credit")
    }
    footer_block = "\n".join(
        "    <p%s>%s</p>" % (' class="credit"' if key == "credit" else "", footer_html[key])
        for key in ("copy", "disclaimer", "credit") if footer_html[key]
    )
    mathjax_block = ("\n" + MATHJAX_HTML) if mathjax else ""
    mathjax_head = ("\n  <style>mjx-container { max-width: 100%; overflow-x: auto; overflow-y: hidden; }</style>"
                    if mathjax else "")

    return """<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="icon" href="data:,">
  <link rel="stylesheet" href="{root}site.css" type="text/css">{mathjax_head}
</head>
<body>
<div id="container">
  <div id="masthead">
    <h1><a href="{home_href}">{site}</a></h1>
    <span class="tagline">{tagline}</span>
    {langbar}
    <p class="desc">{desc}</p>
  </div>
  {nav}
  <div id="main">
{main_inner}
  </div>
  <div id="footer">
{footer_block}
  </div>
</div>{mathjax_block}
</body>
</html>
""".format(
        html_lang=escape(tr.get("html_lang", lang["code"])),
        title=escape(title), root=root,
        home_href=escape(home_href, quote=True),
        langbar=langbar_html(lang, tr, rel_path, langs),
        site=escape(site), tagline=escape(tr["tagline"]),
        desc=escape(tr["masthead_desc"]),
        nav=nav_html(lang, tr, active_page, rel_path),
        main_inner=main_inner,
        footer_block=footer_block,
        mathjax_head=mathjax_head,
        mathjax_block=mathjax_block)


def build_columns_html(lang, tr, cols, rel_path):
    root = page_root(lang, rel_path)
    txt = tr.get("columns", {})
    code = lang["code"]
    labels = {
        "search_count": txt.get("search_count", "显示 {shown} / {total} 篇"),
        "search_empty": txt.get("search_empty", "没有匹配的帖子。"),
        "total": txt.get("total", "共 {total} 篇"),
        "toggle_hide": txt.get("toggle_hide", "收起"),
        "toggle_show": txt.get("toggle_show", "展开"),
    }
    total_posts = sum(len(col.get("posts", [])) for col in cols)
    nav_items = []
    for col in cols:
        cid = col["id"]
        ctitle = pick_loc(col["title"], code)
        count = len(col.get("posts", []))
        nav_items.append(
            '<a href="#col-%s">%s <span class="col-nav-count">%d</span></a>' % (
                escape(cid, quote=True), escape(ctitle), count))
    parts = [
        '<div class="columns-page" data-total="%d">' % total_posts,
        '<div class="col-toolbar">',
        '<div class="col-search-wrap">',
        '<input id="col-search" class="col-search" type="search" autocomplete="off" '
        'placeholder="%s" aria-label="%s">' % (
            escape(txt.get("search_placeholder", "搜索帖子标题、编号或摘要…"), quote=True),
            escape(txt.get("search_placeholder", "搜索帖子标题、编号或摘要…"), quote=True)),
        '<button id="col-search-clear" class="col-clear" type="button" hidden aria-label="%s">×</button>' % escape(
            txt.get("clear", "清空搜索"), quote=True),
        '</div>',
        '<span id="col-search-status" class="col-status" aria-live="polite"></span>',
        '</div>',
        '<nav class="col-nav" aria-label="%s">%s</nav>' % (
            escape(txt.get("nav_label", "专栏快速导航"), quote=True), "".join(nav_items)),
        '<div class="col-sections">',
    ]
    for col in cols:
        cid = col["id"]
        ctitle = pick_loc(col["title"], code)
        desc = pick_loc(col.get("description", ""), code)
        posts = col.get("posts", [])
        tbl_id = "col-table-%s" % cid
        parts.append('<section class="col-section" data-total="%d">' % len(posts))
        parts.append('<div class="col-section-head">')
        parts.append('<h3 id="col-%s">%s</h3>' % (escape(cid, quote=True), escape(ctitle)))
        parts.append('<span class="col-count">%s</span>' % escape(
            labels["total"].replace("{total}", str(len(posts)))))
        if posts:
            parts.append(
                '<button type="button" class="col-toggle" aria-expanded="true" aria-controls="%s">%s</button>' % (
                    escape(tbl_id, quote=True), escape(labels["toggle_hide"])))
        parts.append('</div>')
        if desc:
            parts.append('<p class="col-desc">%s</p>' % escape(desc))
        if not posts:
            parts.append('<p class="note">%s</p>' % escape(txt.get("empty", "暂无帖子。")))
            parts.append('</section>')
            continue
        parts.append('<div class="col-table-wrap" id="%s">' % escape(tbl_id, quote=True))
        parts.append('<table class="col-table">')
        parts.append('<thead><tr><th style="width:150px">%s</th><th>%s</th><th style="width:110px">%s</th></tr></thead><tbody>' % (
            escape(txt.get("id", "帖子编号")),
            escape(txt.get("title", "标题")),
            escape(txt.get("date", "日期"))))
        for post in posts:
            ptitle = pick_loc(post["title"], code)
            psum = pick_loc(post.get("summary", ""), code)
            href = "%s%sposts/%s.html" % (root, out_prefix(lang), post["id"])
            cell = '<a href="%s">%s</a>' % (escape(href, quote=True), escape(ptitle))
            if psum:
                cell += '<br><span class="note">%s</span>' % escape(psum)
            search_text = " ".join([post["id"], ptitle, psum]).lower()
            parts.append('<tr class="col-post-row" data-search="%s"><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (
                escape(search_text, quote=True), escape(post["id"]), cell,
                escape(str(post.get("date", "")))))
        parts.append('</tbody></table></div>')
        parts.append('</section>')
    parts.append('</div>')
    parts.append('<button id="back-to-top" class="back-to-top" type="button" aria-label="%s" title="%s">↑</button>' % (
        escape(txt.get("back_top", "返回顶部"), quote=True), escape(txt.get("back_top", "返回顶部"), quote=True)))
    js_labels = json.dumps(labels, ensure_ascii=False).replace("</", "<\\/")
    js = r"""
<script>
(function () {
  var labels = __LABELS__;
  var input = document.getElementById('col-search');
  var clearBtn = document.getElementById('col-search-clear');
  var status = document.getElementById('col-search-status');
  var sections = Array.prototype.slice.call(document.querySelectorAll('.col-section'));
  var backTop = document.getElementById('back-to-top');
  function fmt(tpl, values) {
    return tpl.replace(/\{(\w+)\}/g, function (_, key) {
      return Object.prototype.hasOwnProperty.call(values, key) ? values[key] : '';
    });
  }
  function countRows() {
    return sections.reduce(function (n, sec) {
      return n + sec.querySelectorAll('tr.col-post-row').length;
    }, 0);
  }
  var total = countRows();
  function setExpanded(sec, expanded) {
    var wrap = sec.querySelector('.col-table-wrap');
    var btn = sec.querySelector('.col-toggle');
    if (!wrap || !btn) return;
    wrap.hidden = !expanded;
    btn.setAttribute('aria-expanded', expanded ? 'true' : 'false');
    btn.textContent = expanded ? labels.toggle_hide : labels.toggle_show;
  }
  function applyFilter() {
    var q = input.value.trim().toLowerCase();
    var shown = 0;
    sections.forEach(function (sec) {
      var rows = Array.prototype.slice.call(sec.querySelectorAll('tr.col-post-row'));
      var visible = 0;
      rows.forEach(function (row) {
        var ok = !q || (row.getAttribute('data-search') || '').indexOf(q) !== -1;
        row.hidden = !ok;
        if (ok) visible++;
      });
      shown += visible;
      sec.hidden = !!q && visible === 0;
      if (q) setExpanded(sec, true);
      var count = sec.querySelector('.col-count');
      if (count) {
        var totalInCol = parseInt(sec.getAttribute('data-total'), 10) || 0;
        count.textContent = q
          ? fmt(labels.search_count, { shown: visible, total: totalInCol })
          : fmt(labels.total, { total: totalInCol });
      }
    });
    status.textContent = q
      ? (shown ? fmt(labels.search_count, { shown: shown, total: total }) : labels.search_empty)
      : fmt(labels.total, { total: total });
    clearBtn.hidden = !q;
  }
  input.addEventListener('input', applyFilter);
  clearBtn.addEventListener('click', function () {
    input.value = '';
    applyFilter();
    input.focus();
  });
  document.addEventListener('keydown', function (e) {
    var tag = (e.target && e.target.tagName || '').toLowerCase();
    var editing = tag === 'input' || tag === 'textarea' || tag === 'select' || (e.target && e.target.isContentEditable);
    if (e.key === '/' && !editing) {
      e.preventDefault();
      input.focus();
      input.select();
    }
  });
  sections.forEach(function (sec) {
    var btn = sec.querySelector('.col-toggle');
    if (!btn) return;
    btn.addEventListener('click', function () {
      var expanded = btn.getAttribute('aria-expanded') === 'true';
      if (input.value.trim()) {
        input.value = '';
        applyFilter();
      }
      setExpanded(sec, !expanded);
    });
  });
  window.addEventListener('scroll', function () {
    if (backTop) backTop.classList.toggle('show', window.scrollY > 420);
  }, { passive: true });
  if (backTop) {
    backTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }
  applyFilter();
})();
</script>""".replace("__LABELS__", js_labels)
    parts.append(js)
    parts.append('</div>')
    return "\n".join(parts)


def build_post_body(lang, tr, col, post, body, rel_path):
    root = page_root(lang, rel_path)
    code = lang["code"]
    txt = tr.get("columns", {})
    col_title = pick_loc(col["title"], code)
    post_title = pick_loc(post["title"], code)
    back = "%s%scolumns.html" % (root, out_prefix(lang))
    bits = []
    if col_title:
        bits.append(escape(col_title))
    bits.append('<code>%s</code>' % escape(post["id"]))
    if post.get("date"):
        bits.append(escape(str(post["date"])))
    if post.get("source"):
        bits.append('<a href="%s">%s</a>' % (
            escape(str(post["source"]), quote=True), escape(txt.get("source", "原文"))))
    header = '<p class="note"><a href="%s">%s</a> · %s</p>\n<h2>%s</h2>' % (
        escape(back, quote=True),
        escape(txt.get("back", "← 返回专栏")),
        " · ".join(bits),
        escape(post_title))
    ignore = ""
    return '%s\n<div class="post-body col-%s%s">\n%s\n</div>' % (
        header, escape(col["id"], quote=True), ignore, body)


def notfound_html(langs, data, mathjax=False):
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
    mathjax_head = ""
    mathjax_block = ""
    if mathjax:
        mathjax_head = """
  <style>
    mjx-container[display="true"] { overflow-x: auto; overflow-y: hidden; max-width: 100%; }
  </style>"""
        mathjax_block = "\n" + MATHJAX_HTML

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
  </style>{mathjax_head}
</head>
<body>
<div id="box">
  <h1><a href="{home}">{site}</a><span class="tag">{tagline}</span></h1>
  {bodies}
  <p style="color:#3B5526;font-size:12px;margin-top:14px;">{credit}</p>
</div>{mathjax_block}
</body>
</html>
""".format(
        html_lang=escape(primary.get("html_lang", "zh-CN")),
        title=escape(title),
        home=escape(home, quote=True),
        site=escape(site),
        tagline=escape(primary.get("tagline", "")),
        bodies=joined,
        mathjax_head=mathjax_head,
        mathjax_block=mathjax_block,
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
    default_code = langs[0]["code"]
    data = {}
    for lang in langs:
        code = lang["code"]
        tr = load_i18n(code)
        for key in ("site_name", "tagline", "masthead_desc"):
            if not isinstance(tr.get(key), str):
                raise SystemExit("i18n/%s.json: missing %s" % (code, key))
        data[code] = tr
        lang["tr"] = tr
    cols = load_columns()

    for lang in langs:
        code = lang["code"]
        tr = lang["tr"]
        outdir = os.path.join(ROOT, lang["out"]) if lang["out"] else ROOT
        for page in site["pages"]:
            pid = page["id"]
            rel_path = pid + ".html"
            body = read_fragment(code, pid)
            if "<!--COLUMNS-->" in body:
                body = body.replace("<!--COLUMNS-->", build_columns_html(lang, tr, cols, rel_path))
            titles = tr.get("titles")
            if not isinstance(titles, dict) or not isinstance(titles.get(pid), str):
                raise SystemExit("i18n/%s.json: missing titles.%s" % (code, pid))
            title = titles[pid].replace("{site}", tr["site_name"])
            html = page_html(lang, tr, pid, rel_path, body, title, langs,
                             wide=page["wide"], mathjax=site["mathjax"])
            path = os.path.join(outdir, *rel_path.split("/"))
            write_file(path, html)
            print("wrote", os.path.relpath(path, ROOT).replace(os.sep, "/"))

        for col in cols:
            for post in col["posts"]:
                pid = post["id"]
                rel_path = "posts/" + pid + ".html"
                body = read_post_fragment(code, pid, default_code)
                body = build_post_body(lang, tr, col, post, body, rel_path)
                post_title = pick_loc(post["title"], code)
                title = "%s - %s" % (post_title, tr["site_name"])
                html = page_html(lang, tr, None, rel_path, body, title, langs,
                                 wide=True, mathjax=site["mathjax"],
                                 content_class="post-page col-" + col["id"])
                path = os.path.join(outdir, *rel_path.split("/"))
                write_file(path, html)
                print("wrote", os.path.relpath(path, ROOT).replace(os.sep, "/"))

    for lang in langs:
        data[lang["code"]]["notfound_body"] = read_fragment(lang["code"], "404")
    write_file(os.path.join(ROOT, "404.html"), notfound_html(
        langs, data, mathjax=site["mathjax"]))
    print("wrote 404.html")
    print("done: %d pages per language, %d languages, %d columns, %d posts" % (
        len(site["pages"]), len(langs), len(cols),
        sum(len(c["posts"]) for c in cols)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
