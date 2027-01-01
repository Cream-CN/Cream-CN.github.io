#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reflow the generated Informatics post fragments without changing their text.

The PDF extractor emits one <p> per visual PDF line.  This script rebuilds
reading paragraphs, merges split heading numbers, groups display-formula
fragments and flattened table rows into compact blocks, and turns figure
captions into <figcaption>.  Visible text is preserved; only markup and
whitespace between fragments change.

Usage: python3 tools/reflow_informatics.py [POSTS_DIR]
"""
import glob
import html
import os
import re
import sys

ID_RE = re.compile(r"^0x[0-9a-fA-F]{8}$")
TOKEN_RE = re.compile(r"<(h[34]|p)>.*?</\1>|<pre>.*?</pre>|<figure>.*?</figure>", re.S)
CJK_RE = re.compile(r"[\u3400-\u9fff]")
STRONG_MATH_RE = re.compile(r"[∑∏∫√≤≥∞∀∃∈∉⊂⊆⊃⊇∪∩⌊⌋⌈⌉ΘΩ∆∇∂±×÷≈≠≡→←↔]")
ASCII_WORD_RE = re.compile(r"[A-Za-z0-9]")
LIST_START_RE = re.compile(r"^(?:\d+\.(?!\d)|[（(]\d+[）)]|[•·▪]|[①-⑳]|\d+[、])")
NUMBERED_NOTE_RE = re.compile(r"^\d+\s")

# For flattened tables, stop before the first prose line after the rows.
# None means the table ends at the next non-<p> element.
TABLE_STOPS = {
    ("0x00000004.html", "表1.1"): "从补码还原真值",
    ("0x00000004.html", "表1.2"): "long 在两类64 位系统上宽度不同",
    ("0x00000004.html", "表1.3"): "判断第k 位写",
    ("0x0000000A.html", "表7.1"): "递归深度本身也是一个工程约束",
    ("0x0000000D.html", "表10.1"): "表中V、E 分别指",
    ("0x0000000D.html", "表10.2"): "两处细节值得停一下",
    ("0x00000011.html", "表14.1"): "坐标由脚本随机生成",
    ("0x00000012.html", "表15.1"): "讲解蚁群算法",
    ("0x00000015.html", "表18.1"): "gap=（目标值",
    ("0x00000015.html", "表18.2"): "12 城与15 城的坐标",
    ("0x00000015.html", "表18.3"): "构造型算法的时间",
    ("0x00000016.html", "表19.1"): "链式前向星用head",
    ("0x00000017.html", "表20.1"): "“被成功松弛的边”留下来",
    ("0x00000018.html", "表21.1"): None,
    ("0x00000027.html", "表36.1"): None,
    ("0x00000028.html", "表37.1"): "讲解点染色",
    ("0x00000029.html", "表38.1"): "割点是使连通块增多",
    ("0x0000002A.html", "表39.1"): "可行流的Dinic 实现如下",
    ("0x00000030.html", "表45.1"): None,
    ("0x00000030.html", "表45.2"): "以上运算在n = 500",
    ("0x00000032.html", "表47.1"): "讲解线性筛",
    ("0x00000037.html", "表52.1"): "讲解二项分布",
    ("0x00000038.html", "表53.1"): "讲解期望例题",
    ("0x0000003D.html", "表58.1"): "取舍可以概括为",
    ("0x0000003D.html", "表58.2"): "选择建议：",
    ("0x0000003D.html", "表58.3"): "CTS 级的要求可以拆成",
    ("0x0000003E.html", "表59.1"): "表59.1 的随机化列按单向协议",
    ("0x0000003E.html", "表59.2"): None,
    ("0x0000003F.html", "表A.1"): "指数与阶乘的绝对规模",
    ("0x0000003F.html", "表A.2"): "讲解数据范围",
    ("0x00000041.html", "表C.1"): "调试时至少维护三个不变量",
    ("0x00000045.html", "表G.1"): "分工不变",
    ("0x00000045.html", "表G.2"): None,
    ("0x00000046.html", "表H.1"): "Windows 上可以装",
    ("0x00000046.html", "表H.2"): "命令名不同",
    ("0x00000046.html", "表H.3"): "接到终端",
}

TABLE_CAPTION_RE = re.compile(r"^表\s*(\d+|[A-Z]+\.\d+|\d+\.\d+)\s+\S")
TABLE_REFERENCE_RE = re.compile(r"^表\s*(?:\d+\.\d+|[A-Z]+\.\d+)\s+(?:的|是|把|汇|给|列|说|按|可|对|里|也|所)")
FIGURE_CAPTION_RE = re.compile(r"^图\s*(?:\d+|[A-Z]+\.\d+|\d+\.\d+)\s+\S")

# Captionless flattened tables: start line -> first prose line after the rows.
EXTRA_TABLE_STARTS = {
    ("0x00000003.html", "记号约定"): "全书结构与《NOI",
    ("0x00000003.html", "全书结构与《NOI"): "“状态”与“阶段”",
    ("0x00000018.html", "技术适用问题复杂度关键差别"): "表中的T 是单次",
}


def text_of(token):
    return html.unescape(re.sub(r"<[^>]+>", "", token)).strip()


def inner_of(token):
    return re.sub(r"^<[ph][34]?>|</[ph][34]?>$", "", token, flags=re.S)


def tokenize(source):
    tokens = TOKEN_RE.findall(source)
    # TOKEN_RE has one capture group; rebuild with group(0) through finditer.
    tokens = [m.group(0) for m in TOKEN_RE.finditer(source)]
    leftover = TOKEN_RE.sub("", source).strip()
    if leftover:
        raise ValueError("unrecognized markup left in fragment: %r" % leftover[:80])
    return tokens


def merge_split_headings(tokens):
    out = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.startswith("<h3>") and i + 1 < len(tokens) and tokens[i + 1].startswith("<h3>"):
            a, b = text_of(t), text_of(tokens[i + 1])
            sep = " " if a and b and ASCII_WORD_RE.match(a[-1]) else ""
            out.append("<h3>%s%s%s</h3>" % (inner_of(t), sep, inner_of(tokens[i + 1])))
            i += 2
        else:
            out.append(t)
            i += 1
    return out


def heading_class(tag, text):
    if tag == "h4":
        return "subsection-title"
    if re.match(r"^第[一二三四五六七八九十百零〇\d]+部分", text):
        return "part-title"
    if re.match(r"^第[一二三四五六七八九十百零〇\d]+章", text):
        return "chapter-title"
    if text == "附录" or re.match(r"^附录\s*[A-Z]", text):
        return "appendix-title"
    return "section-title"


def is_equation_number(t):
    return bool(re.fullmatch(r"\(\d+\.\d+\)", t))


def is_formula_fragment(text):
    t = text.strip()
    if not t or t.endswith(("。", "！", "？")):
        return False
    if is_equation_number(t) or re.search(r"\(\d+\.\d+\)$", t):
        return True
    cjk = len(CJK_RE.findall(t))
    if cjk >= 2:
        return False
    if STRONG_MATH_RE.search(t):
        return True
    if cjk == 0 and len(t) <= 36 and re.search(r"[A-Za-z0-9α-ωΑ-Ω]", t):
        # Lines made only of variables, numbers and operators.
        if not re.search(r"[，；。！？]", t):
            return True
    return False


def strong_formula(text):
    t = text.strip()
    return is_equation_number(t) or bool(re.search(r"\(\d+\.\d+\)$", t)) or bool(STRONG_MATH_RE.search(t))


def needs_space(left, right):
    if not left or not right:
        return False
    a, b = left[-1], right[0]
    if ASCII_WORD_RE.match(a) and ASCII_WORD_RE.match(b):
        return True
    if a in ",;:!?" and ASCII_WORD_RE.match(b):
        return True
    if a == "." and ASCII_WORD_RE.match(b) and not (len(left) >= 2 and left[-2].isdigit()):
        return True
    return False


def terminal_sentence(text):
    t = text.rstrip()
    t = re.sub(r"[”’」』）】》]+$", "", t)
    if not t:
        return False
    if t.endswith(("。", "！", "？", "!", "?", ".")):
        return True
    return False


def should_break(prev_text, next_text):
    prev = prev_text.rstrip()
    nxt = next_text.lstrip()
    if not prev or not nxt:
        return True
    if prev.endswith(".") and nxt[0].isdigit():
        return False
    if terminal_sentence(prev):
        if nxt[0] in "”’」』）】》":
            return False
        return True
    if prev.endswith(("：", ":")):
        return True
    if LIST_START_RE.match(nxt):
        return True
    return False


def join_fragments(left, right):
    ltext = html.unescape(re.sub(r"<[^>]+>", "", left)).rstrip()
    rtext = html.unescape(re.sub(r"<[^>]+>", "", right)).lstrip()
    sep = " " if needs_space(ltext, rtext) else ""
    return left.rstrip() + sep + right.lstrip()


def paragraph_class(text):
    t = text.strip()
    if t.startswith("本章导引"):
        return "lead"
    if t.startswith("讲解"):
        return "commentary"
    if re.match(r"^例\s*[A-Z]?\d+(?:\.\d+)?", t) or re.match(r"^例[一二三四五六七八九十]+", t):
        return "example"
    if re.match(r"^(?:\d+\.(?!\d)|[•·▪]|[①-⑳]|\d+[、]|\d+\.\d+)", t) or NUMBERED_NOTE_RE.match(t):
        return "list-item"
    return "para"


def split_appendix_answers(tokens, filename):
    """Appendix I batches many short answers in single PDF lines."""
    if filename != "0x00000047.html":
        return tokens
    out = []
    heading_re = re.compile(r"^(?:第\s*\d+\s*章|附录\s*[A-Z]|\d+\.\d+\s)")
    answer_break_re = re.compile(r"(?<=。)(?=\d+\.\d+(?=[\u3400-\u9fffA-Za-z\s]|$)|\d+(?:\s|$))")
    for t in tokens:
        if t.startswith("<p>"):
            txt = text_of(t)
            inner = inner_of(t)
            if len(txt) < 60 and txt.endswith("）") and heading_re.match(txt):
                out.append('<h4 class="answer-chapter">%s</h4>' % inner)
                continue
            parts = answer_break_re.split(inner)
            if len(parts) > 1:
                for part in parts:
                    part = part.strip()
                    if part:
                        out.append("<p>%s</p>" % part)
                continue
        out.append(t)
    return out


def find_table_ranges(tokens, filename):
    ranges = {}
    consumed = set()
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if not t.startswith("<p>"):
            i += 1
            continue
        txt = text_of(t)
        extra_stop = None
        for (fname, start_prefix), stop_prefix in EXTRA_TABLE_STARTS.items():
            if fname == filename and txt.startswith(start_prefix):
                extra_stop = stop_prefix
                break
        m = TABLE_CAPTION_RE.match(txt)
        table_stop = None
        is_table = False
        if extra_stop is not None:
            table_stop = extra_stop
            is_table = True
        elif (m and not txt.endswith("。") and len(txt) <= 90
                and not TABLE_REFERENCE_RE.match(txt)
                and txt.split()[0] in {k[1] for k in TABLE_STOPS if k[0] == filename}):
            label = txt.split()[0]
            if (filename, label) not in TABLE_STOPS:
                raise ValueError("%s: table caption without a stop rule: %s" % (filename, txt))
            table_stop = TABLE_STOPS[(filename, label)]
            is_table = True
        if is_table:
            j = i + 1
            if table_stop is None:
                while j < len(tokens) and tokens[j].startswith("<p>"):
                    j += 1
            else:
                found = False
                while j < len(tokens) and tokens[j].startswith("<p>"):
                    if text_of(tokens[j]).startswith(table_stop):
                        found = True
                        break
                    j += 1
                if not found:
                    raise ValueError("%s: stop rule not found for %s: %s" % (filename, txt, table_stop))
            ranges[i] = j
            consumed.update(range(i, j))
            i = j
        else:
            i += 1
    return ranges, consumed


def reflow_file(path, dry_run=False):
    filename = os.path.basename(path)
    source = open(path, encoding="utf-8").read()
    tokens = merge_split_headings(tokenize(source))
    tokens = split_appendix_answers(tokens, filename)
    table_ranges, protected = find_table_ranges(tokens, filename)

    # Merge a figure and its following caption into a semantic <figure>.
    figure_captions = set()
    for i, t in enumerate(tokens[:-1]):
        if t.startswith("<figure") and tokens[i + 1].startswith("<p>"):
            if FIGURE_CAPTION_RE.match(text_of(tokens[i + 1])):
                figure_captions.add(i + 1)

    # Formula block runs (consecutive math-looking fragments).
    formula_runs = {}
    i = 0
    while i < len(tokens):
        if i in protected or i in figure_captions or not tokens[i].startswith("<p>"):
            i += 1
            continue
        if not is_formula_fragment(text_of(tokens[i])):
            i += 1
            continue
        j = i + 1
        while (j < len(tokens) and j not in protected and j not in figure_captions
               and tokens[j].startswith("<p>") and is_formula_fragment(text_of(tokens[j]))):
            j += 1
        if j - i >= 2 or strong_formula(text_of(tokens[i])):
            formula_runs[i] = j
            i = j
        else:
            i += 1

    # Atomic items.
    items = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if i in table_ranges:
            j = table_ranges[i]
            items.append({"type": "table", "tokens": tokens[i:j]})
            i = j
        elif t.startswith("<figure"):
            fig = t
            if i + 1 < len(tokens) and (i + 1) in figure_captions:
                cap = tokens[i + 1]
                cap_text = text_of(cap)
                img = re.search(r"<img\b[^>]*>", fig, re.S).group(0)
                img = re.sub(r'alt="[^"]*"', 'alt="%s"' % html.escape(cap_text, quote=True), img, count=1)
                fig = '<figure class="post-figure">%s<figcaption>%s</figcaption></figure>' % (
                    img, inner_of(cap))
                i += 2
            else:
                fig = re.sub(r"^<figure>", '<figure class="post-figure">', fig, count=1)
                i += 1
            items.append({"type": "figure", "html": fig})
        elif i in formula_runs:
            j = formula_runs[i]
            items.append({"type": "formula", "tokens": tokens[i:j]})
            i = j
        elif t.startswith('<h4 class="answer-chapter">'):
            items.append({"type": "heading", "html": t})
            i += 1
        elif t.startswith("<h3>") or t.startswith("<h4>"):
            tag = "h3" if t.startswith("<h3>") else "h4"
            inner = inner_of(t)
            items.append({"type": "heading",
                          "html": '<%s class="%s">%s</%s>' % (
                              tag, heading_class(tag, text_of(t)), inner, tag)})
            i += 1
        elif t.startswith("<pre"):
            items.append({"type": "pre", "html": t})
            i += 1
        elif t.startswith("<p>"):
            items.append({"type": "p", "inner": inner_of(t)})
            i += 1
        else:
            raise ValueError("unexpected token: %r" % t[:60])

    # Rebuild paragraphs from runs of remaining <p> items.
    out = []
    i = 0
    paragraph_count = 0
    while i < len(items):
        it = items[i]
        if it["type"] == "p":
            parts = [it["inner"]]
            prev_text = text_of("<p>%s</p>" % it["inner"])
            j = i + 1
            while j < len(items) and items[j]["type"] == "p":
                nxt_inner = items[j]["inner"]
                nxt_text = text_of("<p>%s</p>" % nxt_inner)
                if should_break(prev_text, nxt_text):
                    break
                parts[-1] = join_fragments(parts[-1], nxt_inner)
                prev_text = text_of("<p>%s</p>" % parts[-1])
                j += 1
            combined = parts[0]
            # join_fragments already folds all continuations into parts[-1].
            combined_text = text_of("<p>%s</p>" % combined)
            cls = paragraph_class(combined_text)
            out.append('<p class="%s">%s</p>' % (cls, combined))
            paragraph_count += 1
            i = j
        elif it["type"] == "table":
            ts = it["tokens"]
            cap = ts[0]
            cap_text = text_of(cap)
            rows = ts[1:]
            if not rows:
                out.append('<p class="table-caption">%s</p>' % inner_of(cap))
            else:
                block = ['<div class="table-block" role="group" aria-label="%s">' %
                         html.escape(cap_text, quote=True),
                         '<p class="table-caption">%s</p>' % inner_of(cap)]
                for row in rows:
                    block.append('<p class="table-row">%s</p>' % inner_of(row))
                block.append("</div>")
                out.append("\n".join(block))
            i += 1
        elif it["type"] == "formula":
            lines = ["<div class=\"formula-block\">"]
            for t in it["tokens"]:
                lines.append('<p class="formula-line">%s</p>' % inner_of(t))
            lines.append("</div>")
            out.append("\n".join(lines))
            i += 1
        else:
            out.append(it["html"])
            i += 1

    result = "\n".join(out) + "\n"
    if not dry_run:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(result)
    return {
        "paragraphs": paragraph_count,
        "tables": len(table_ranges),
        "formulas": len(formula_runs),
        "captions": len(figure_captions),
    }


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content", "zh-CN", "posts")
    files = []
    for p in sorted(glob.glob(os.path.join(root, "0x*.html"))):
        m = re.match(r"^0x([0-9A-Fa-f]{8})\.html$", os.path.basename(p))
        if m and int(m.group(1), 16) >= 3:
            files.append(p)
    if len(files) != 70:
        raise SystemExit("expected 70 informatics posts, found %d" % len(files))
    totals = {"paragraphs": 0, "tables": 0, "formulas": 0, "captions": 0}
    for p in files:
        stats = reflow_file(p)
        for k in totals:
            totals[k] += stats[k]
    print("reflowed %d posts: %s" % (len(files), totals))


if __name__ == "__main__":
    main()
