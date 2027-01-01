# -*- coding: utf-8 -*-
"""gb.py — 高考真题年度建库：本地处理链路（学科无关）

子命令（按顺序执行）：
  extract   解压学科网 zip，整理成「一套一卷一个文件夹」
  convert   docx -> markdown（还原真上下标、按序抽图）
  fiximg    图片等比压缩、清理无意义微图
  parse     markdown -> 题目 JSON（切题 / 题型 / 分值）
  enrich    图片清单 + 难度值/档位/判据
  kp        知识点关键词预标注（产出草稿与复核清单）
  check     全量质检

学科差异全部由 subjects/<name>.json 提供，本脚本不含任何学科硬编码。
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys
import zipfile

SUB = {"0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄", "5": "₅", "6": "₆", "7": "₇",
       "8": "₈", "9": "₉", "+": "₊", "-": "₋", "−": "₋", "=": "₌", "(": "₍", ")": "₎",
       "a": "ₐ", "e": "ₑ", "h": "ₕ", "i": "ᵢ", "j": "ⱼ", "k": "ₖ", "l": "ₗ", "m": "ₘ",
       "n": "ₙ", "o": "ₒ", "p": "ₚ", "r": "ᵣ", "s": "ₛ", "t": "ₜ", "u": "ᵤ", "v": "ᵥ",
       "x": "ₓ"}
SUP = {"0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷",
       "8": "⁸", "9": "⁹", "+": "⁺", "-": "⁻", "−": "⁻", "=": "⁼", "(": "⁽", ")": "⁾",
       "n": "ⁿ", "i": "ⁱ", "s": "ˢ", "t": "ᵗ", "a": "ᵃ", "b": "ᵇ", "c": "ᶜ", "d": "ᵈ",
       "e": "ᵉ", "g": "ᵍ", "k": "ᵏ", "m": "ᵐ", "o": "ᵒ", "p": "ᵖ", "r": "ʳ", "u": "ᵘ",
       "v": "ᵛ", "w": "ʷ", "x": "ˣ", "y": "ʸ", "z": "ᶻ"}

IMG = re.compile(r"\{\{IMG:([^}]+)\}\}")
JUNK_EXT = (".wmf", ".emf")
QNO = re.compile(r"^(\d{1,2})\s*[.．]\s*(?!\d)")
ANS_LINE = re.compile(r"^【答案】\s*(.*)$")
EXP_LINE = re.compile(r"^【解析】")
DETAIL = re.compile(r"^【(\d{1,2})题详解】")
SEC = re.compile(r"^([一二三四五六七八九十]+)\s*[、.．]\s*(.*)$")

# 组卷网导出件（试卷下载 → DOCX）的字段标注，五项每题各一个，顺序固定
ZJ_ANS = re.compile(r"^【答案】\s*(.*)$")
ZJ_DIFF = re.compile(r"^【难度】\s*([\d.]+)")
ZJ_KP = re.compile(r"^【知识点】\s*(.*)$")
ZJ_ANA = re.compile(r"^【分析】")
ZJ_DET = re.compile(r"^【详解】")
ZJ_TAGS = (ZJ_ANS, ZJ_DIFF, ZJ_KP, ZJ_ANA, ZJ_DET)


# ---------------------------------------------------------------- 配置

def load_cfg(path, year):
    """读学科配置，把 *_by_year 里对应年份的值合并到基础字段上"""
    cfg = json.load(open(path, encoding="utf-8"))
    y = str(year)
    for key in ("structure", "score", "papers"):
        over = (cfg.get(key + "_by_year") or {}).get(y)
        if over:
            base = dict(cfg.get(key) or {})
            base.update(over)
            cfg[key] = base
    return cfg


def die(msg):
    print("错误: " + msg, file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------- extract

def cmd_extract(a):
    cfg = load_cfg(a.subject, a.year)
    short = cfg.get("short", "")
    os.makedirs(a.out, exist_ok=True)
    pat = re.compile(a.pattern.replace("{year}", str(a.year)).replace("{short}", short))
    zips = sorted(glob.glob(os.path.join(a.src, "*.zip")))
    if not zips:
        die("没找到 zip：%s" % a.src)

    done = []
    for z in zips:
        tmp = os.path.join(a.out, "_tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        os.makedirs(tmp, exist_ok=True)
        with zipfile.ZipFile(z) as zf:
            for info in zf.infolist():
                raw = info.filename
                # 学科网 zip 内文件名常是 GBK 被当 cp437 解出的乱码
                try:
                    name = raw.encode("cp437").decode("gbk")
                except (UnicodeEncodeError, UnicodeDecodeError):
                    name = raw
                target = os.path.join(tmp, os.path.basename(name))
                if info.is_dir():
                    continue
                with zf.open(info) as fi, open(target, "wb") as fo:
                    shutil.copyfileobj(fi, fo)

        hit = None
        for fn in os.listdir(tmp):
            if fn.lower().endswith(".docx") or fn.lower().endswith(".doc"):
                if pat.search(fn):
                    hit = fn
                    break
        if not hit:
            mm = None
            for fn in os.listdir(tmp):
                mm = pat.search(fn)
                if mm:
                    hit = fn
                    break
        if not hit:
            print("  [跳过] 无法识别卷种：%s" % os.path.basename(z))
            shutil.rmtree(tmp, ignore_errors=True)
            continue

        m = pat.search(hit)
        folder = os.path.join(a.out, re.sub(r"\.(docx?|DOCX?)$", "", hit))
        os.makedirs(folder, exist_ok=True)
        ver = "解析版" if "解析版" in hit else ("原卷版" if "原卷版" in hit else "试卷")
        dst = os.path.join(folder, "%d年高考%s%s真题（%s）.docx"
                           % (a.year, m.group(1), short, ver))
        shutil.move(os.path.join(tmp, hit), dst)
        shutil.rmtree(tmp, ignore_errors=True)
        done.append((m.group(1), ver, os.path.basename(dst)))

    print("%-12s%-8s%s" % ("卷种", "版本", "文件"))
    for r in done:
        print("%-12s%-8s%s" % r)
    print("\n共解压 %d 份" % len(done))


# ---------------------------------------------------------------- convert

def _run_text(run):
    t = run.text
    if not t:
        return ""
    try:
        is_sub = bool(run.font.subscript)
        is_sup = bool(run.font.superscript)
    except Exception:
        is_sub = is_sup = False
    if is_sub:
        return "".join(SUB.get(c, c) for c in t)
    if is_sup:
        return "".join(SUP.get(c, c) for c in t)
    return t


A_BLIP = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
R_EMBED = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
V_IMAGE = "{urn:schemas-microsoft-com:vml}imagedata"
R_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


class Walker(object):
    """按 document.xml 顺序命名图片，过滤 wmf/emf 空白微图"""

    def __init__(self, docx_path, out_dir):
        shutil.rmtree(out_dir, ignore_errors=True)
        os.makedirs(out_dir, exist_ok=True)
        self.z = zipfile.ZipFile(docx_path)
        rels = self.z.read("word/_rels/document.xml.rels")
        import xml.etree.ElementTree as ET
        self.rel = {r.get("Id"): (r.get("Target") or "") for r in ET.fromstring(rels)}
        self.cache, self.k, self.skipped = {}, 0, 0
        self.out_dir = out_dir

    def name_for(self, rid):
        tgt = self.rel.get(rid, "")
        if "media/" not in tgt:
            return None
        if rid in self.cache:
            return self.cache[rid]
        ext = os.path.splitext(tgt)[1].lower() or ".png"
        if ext in JUNK_EXT:          # Word 内嵌空白微图，无意义
            self.skipped += 1
            self.cache[rid] = None
            return None
        src = tgt if tgt.startswith("word/") else "word/" + tgt
        self.k += 1
        fn = "img%03d%s" % (self.k, ext)
        try:
            with self.z.open(src) as fi, open(os.path.join(self.out_dir, fn), "wb") as fo:
                shutil.copyfileobj(fi, fo)
        except KeyError:
            self.k -= 1
            return None
        self.cache[rid] = fn
        return fn


def _para_images(p, walker):
    out = []
    for blip in p._p.findall(".//" + A_BLIP):
        fn = walker.name_for(blip.get(R_EMBED))
        if fn:
            out.append(fn)
    for im in p._p.findall(".//" + V_IMAGE):
        fn = walker.name_for(im.get(R_ID))
        if fn:
            out.append(fn)
    return out


def _convert_one(docx_path, md_path, img_dir):
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    from docx.oxml.ns import qn

    walker = Walker(docx_path, img_dir)
    doc = Document(docx_path)
    buf = []

    def emit_para(p):
        for fn in _para_images(p, walker):
            buf.append("{{IMG:%s}}" % fn)
        txt = "".join(_run_text(r) for r in p.runs).strip()
        if not txt:
            return
        st = (p.style.name or "").lower()
        buf.append(("## " + txt) if st.startswith(("heading", "标题", "title")) else txt)

    def emit_table(tbl):
        rows = []
        for row in tbl.rows:
            cells = []
            for c in row.cells:
                parts = []
                for p in c.paragraphs:
                    for fn in _para_images(p, walker):
                        parts.append("{{IMG:%s}}" % fn)
                    t = "".join(_run_text(r) for r in p.runs).strip()
                    if t:
                        parts.append(t)
                cells.append(" ".join(parts).replace("|", "／").replace("\n", " "))
            rows.append(cells)
        if not rows:
            return
        w = max(len(r) for r in rows)
        rows = [r + [""] * (w - len(r)) for r in rows]
        buf.append("| " + " | ".join(rows[0]) + " |")
        buf.append("|" + "---|" * w)
        for r in rows[1:]:
            buf.append("| " + " | ".join(r) + " |")

    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            emit_para(Paragraph(child, doc))
        elif child.tag == qn("w:tbl"):
            emit_table(Table(child, doc))
    walker.z.close()

    text = re.sub(r"\n{3,}", "\n\n", "\n\n".join(buf)).strip()
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(text)
    return len(text), walker.k, walker.skipped


def cmd_convert(a):
    cfg = load_cfg(a.subject, a.year)
    short = cfg.get("short", "")
    pat = re.compile(r"%d年高考(.+?)%s真题" % (a.year, short))
    os.makedirs(a.md, exist_ok=True)
    os.makedirs(a.images, exist_ok=True)
    rows = []
    for folder in sorted(os.listdir(a.src)):
        d = os.path.join(a.src, folder)
        if not os.path.isdir(d) or folder.startswith("_"):
            continue
        m = pat.search(folder)
        if not m:
            print("  [跳过] 未识别文件夹：%s" % folder)
            continue
        code = m.group(1).replace("卷", "")
        target = None
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".docx") and "解析" in fn:
                target = os.path.join(d, fn)
                break
        if not target:
            for fn in sorted(os.listdir(d)):
                if fn.endswith(".docx"):
                    target = os.path.join(d, fn)
                    break
        if not target:
            rows.append((code, "缺 docx", 0, 0, 0))
            continue
        try:
            n, imgs, skip = _convert_one(target, os.path.join(a.md, code + ".md"),
                                         os.path.join(a.images, code))
            rows.append((code, "OK", n, imgs, skip))
        except Exception as e:
            rows.append((code, "FAIL:" + str(e)[:40], 0, 0, 0))
    print("%-12s%-12s%8s%6s%6s" % ("卷种", "状态", "字符", "图片", "剔除微图"))
    for r in rows:
        print("%-12s%-12s%8d%6d%6d" % r)


# ---------------------------------------------------------------- fiximg

def cmd_fiximg(a):
    try:
        from PIL import Image
    except ImportError:
        die("需要 Pillow：pip install pillow")
    shutil.rmtree  # noqa
    resized = optimized = 0
    before = after = 0
    for p in sorted(glob.glob(os.path.join(a.images, "*", "*"))):
        if not os.path.isfile(p) or os.path.splitext(p)[1].lower() in JUNK_EXT:
            continue
        before += os.path.getsize(p)
        try:
            im = Image.open(p)
        except Exception:
            continue
        w, h = im.size
        scale = min(a.max_w / w, a.max_h / h, 1.0)
        if scale < 1.0:
            im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
            resized += 1
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGB") if os.path.splitext(p)[1].lower() in (".jpg", ".jpeg") else im
        if os.path.splitext(p)[1].lower() in (".jpg", ".jpeg"):
            im.save(p, "JPEG", quality=a.quality, optimize=True)
        else:
            im.save(p, optimize=True)
        optimized += 1
        after += os.path.getsize(p)
    print("图片 %d 张，等比缩小 %d 张" % (optimized, resized))
    print("体积 %.1fMB -> %.1fMB" % (before / 1e6, after / 1e6))


# ---------------------------------------------------------------- parse

def _score_of(cfg, code, num):
    for a, b, s in cfg.get("score", {}).get(code, []):
        if a <= num <= b:
            return s
    return 0


def _section_type(cfg, text):
    kw = cfg.get("type_keywords", {})
    for t in ("多项选择题", "非选择题", "单项选择题"):
        for k in kw.get(t, []):
            if k in text:
                m = re.search(r"每小?题\s*(\d+(?:\.\d+)?)\s*分", text)
                return t, (int(float(m.group(1))) if m else 0)
    return None, 0


def _sections(lines, cfg):
    """逐行记录当前所属大题：{行号: (题型, 每小问分)}，分节标题之后的行归入该节"""
    out, cur, cur_sc = {}, None, 0
    for i, ln in enumerate(lines):
        s = ln.strip()
        if SEC.match(s):
            t, sc = _section_type(cfg, s)
            if t:
                cur, cur_sc = t, sc
            out[i] = (cur, cur_sc)
            continue
        out[i] = (cur, cur_sc)
    return out


def _finalize(cfg, code, num, body, ans, exp, sec):
    """两种来源共用的收尾：剥残留标注 → 切题干/选项 → 定题型 → 算分值

    exp 传入的是兜底值（【N题详解】那种）。正文里的【解析】优先级更高：
    同一份卷子里，详解编号可能与题号错位，正文自带的更可靠。
    """
    letters = cfg.get("option_letters", "ABCD")
    mi = body.find("【解析】")
    if mi >= 0:
        seg = body[mi + len("【解析】"):].strip()
        if seg:
            exp = seg
        body = body[:mi].strip()
    ai = body.find("【答案】")
    if ai >= 0:
        if not ans:
            ans = body[ai + len("【答案】"):].strip()
        body = body[:ai].strip()
    stem, opts = body, ""
    mo = re.search(r"(?<![A-Za-z])A\s*[.．]", body)
    last = re.search(r"(?<![A-Za-z])%s\s*[.．]" % letters[-1], body)
    if mo and last:
        stem, opts = body[:mo.start()].strip(), body[mo.start():].strip()
    qtype, qscore = sec or (None, 0)
    if qtype is None:
        qtype = (cfg["types"][0] if opts else cfg["types"][-1])
    elif qtype == cfg["types"][0] and not opts:
        qtype = cfg["types"][-1]
    st = cfg.get("structure", {}).get(code)
    if st:
        ns, nm = st
        if num <= ns:
            qtype = cfg["types"][0]
        elif num <= ns + nm:
            qtype = cfg["types"][1] if len(cfg["types"]) > 1 else cfg["types"][0]
        else:
            qtype = cfg["types"][-1]
    if code in cfg.get("score", {}):
        # 分值表命中即用；非选择题若未在表中给出区间，自然落到 0
        qscore = _score_of(cfg, code, num)
    elif qtype == cfg["types"][-1]:
        qscore = 0
    return {"num": num, "type": qtype, "score": qscore,
            "stem": stem, "opts": opts, "ans": ans, "exp": exp}


def parse_paper_zj(cfg, code, text):
    """组卷网导出件的切题方式：题号 1..N 顺序递增切块，块内按标注取字段

    与学科网解析版的差别：
      - 答案在题后，且紧跟【难度】【知识点】，全篇没有【解析】行
      - 解析拆成【分析】+【详解】两段
    所以不能沿用学科网「以【答案】为锚点回找题干」那套：本题答案与下一题
    题干之间没有边界标记，锚点会一路吞到篇尾。
    """
    lines = text.splitlines()
    n = len(lines)
    secat = _sections(lines, cfg)
    starts, expect = [], 1
    for i, ln in enumerate(lines):
        m = QNO.match(ln.strip())
        if m and int(m.group(1)) == expect:
            starts.append((i, expect))
            expect += 1

    out = []
    for idx, (li, num) in enumerate(starts):
        end = starts[idx + 1][0] if idx + 1 < len(starts) else n
        body_parts, exp_parts = [], []
        ans = diff = kp = ""
        mode = "body"
        for raw in lines[li:end]:
            ln = raw.strip()
            if not ln:
                continue
            if any(t.match(ln) for t in ZJ_TAGS):
                if ZJ_ANS.match(ln):
                    ans, mode = ZJ_ANS.match(ln).group(1).strip(), "meta"
                elif ZJ_DIFF.match(ln):
                    diff, mode = ZJ_DIFF.match(ln).group(1), "meta"
                elif ZJ_KP.match(ln):
                    kp, mode = ZJ_KP.match(ln).group(1).strip(), "meta"
                else:
                    mode = "exp"
                exp_parts.append(ln) if mode == "exp" else None
                continue
            if mode == "body":
                body_parts.append(ln)
            elif mode == "exp":
                exp_parts.append(ln)
            else:
                # 答案行的续行（组卷网多数在一行内，个别卷会折行）
                ans = (ans + " " + ln).strip() if ans else ln
        rec = _finalize(cfg, code, num,
                        QNO.sub("", "\n".join(body_parts), count=1).strip(),
                        ans, "\n".join(exp_parts).strip(), secat.get(li, (None, 0)))
        rec["zj_diff"] = diff
        rec["zj_kp"] = kp
        out.append(rec)
    return out


def parse_paper(cfg, code, text):
    lines = text.splitlines()
    n = len(lines)
    ans_at = [i for i, ln in enumerate(lines) if ANS_LINE.match(ln.strip())]
    ranges = []
    for i in ans_at:
        j = i + 1
        while j < n and not EXP_LINE.match(lines[j]):
            j += 1
        ranges.append((i, j))
    in_ans = set()
    for a, b in ranges:
        in_ans.update(range(a, b))

    no_anchor = code in (cfg.get("no_answer_line") or [])
    starts = []
    if no_anchor:
        # 无【答案】行的卷种：题干按 1..N 顺序编号，直接顺序识别
        expect = 1
        for i, ln in enumerate(lines):
            m = QNO.match(ln)
            if m and int(m.group(1)) == expect:
                starts.append((i, expect))
                expect += 1
    else:
        # 以【答案】为锚点回找题干：真题离自己的答案最近，
        # 解析正文里的「1. 2.」枚举在答案之后，不会误伤
        found = {}
        for ai in ans_at:
            for j in range(ai - 1, -1, -1):
                m = QNO.match(lines[j])
                if m and j not in in_ans:
                    found.setdefault(int(m.group(1)), j)
                    break
        nums = sorted(found)
        if nums:
            for num in range(1, max(nums) + 1):
                if num in found:
                    continue
                cands = [i for i, ln in enumerate(lines)
                         if QNO.match(ln) and int(QNO.match(ln).group(1)) == num and i not in in_ans]
                if not cands:
                    continue
                after = [i for i in cands if i > found.get(num - 1, -1)]
                found[num] = (after or cands)[-1]
        starts = sorted((li, num) for num, li in found.items())

    # 大题归属
    secat = _sections(lines, cfg)
    sec_of = {num: secat.get(li, (None, 0)) for li, num in starts}

    answers, details = {}, {}
    for a, b in ranges:
        tail = [lines[k].strip() for k in range(a + 1, b) if lines[k].strip()]
        body = (ANS_LINE.match(lines[a]).group(1).strip() + " " + " ".join(tail)).strip()
        owner = 0
        for li, num in starts:
            if li < a:
                owner = num
        items = re.findall(r"(?<![\d.])(\d{1,2})\s*[.．]\s*([A-D]{1,4}|[①②③④]{1,4}|[^\s]{1,12})", body)
        nums = [int(k) for k, _ in items]
        if (items and nums == sorted(set(nums)) and nums[-1] == owner
                and nums[0] <= owner and owner - nums[0] <= 12):
            for k, v in items:
                answers.setdefault(int(k), v)
        elif owner:
            answers.setdefault(owner, body)
    for i, ln in enumerate(lines):
        m = DETAIL.match(ln)
        if not m:
            continue
        buf = []
        for k in range(i + 1, n):
            if DETAIL.match(lines[k]):
                break
            buf.append(lines[k])
        details[int(m.group(1))] = "\n".join(buf).strip()

    out = []
    for idx, (li, num) in enumerate(starts):
        end = starts[idx + 1][0] if idx + 1 < len(starts) else n
        body = QNO.sub("", "\n".join(lines[li:end]), count=1).strip()
        out.append(_finalize(cfg, code, num, body, answers.get(num, ""),
                             details.get(num, ""), sec_of.get(num, (None, 0))))
    return out


def cmd_parse(a):
    cfg = load_cfg(a.subject, a.year)
    if not cfg.get("papers"):
        die("配置缺 papers")
    zj = a.src == "zujuan"
    all_q, rep = [], []
    for code in sorted(os.listdir(a.md)):
        if not code.endswith(".md"):
            continue
        key = code[:-3]
        text = open(os.path.join(a.md, code), encoding="utf-8").read()
        try:
            qs = parse_paper_zj(cfg, key, text) if zj else parse_paper(cfg, key, text)
        except Exception as e:
            rep.append((key, 0, 0, 0, 0, 0, 0, "ERR:" + str(e)[:30]))
            continue
        paper = cfg["papers"].get(key, {"name": key + "卷", "full": "%d年高考%s卷 %s"
                                        % (a.year, key, cfg.get("short", ""))})
        rep.append((key, len(qs),
                    sum(1 for q in qs if q["type"] == cfg["types"][0]),
                    sum(1 for q in qs if len(cfg["types"]) > 1 and q["type"] == cfg["types"][1]),
                    sum(1 for q in qs if q["type"] == cfg["types"][-1]),
                    sum(1 for q in qs if not q["ans"]),
                    sum(1 for q in qs if not q["exp"]),
                    sum(q["score"] for q in qs)))
        for q in qs:
            rec = {
                "题目ID": "%d-%s-%02d" % (a.year, paper["name"].replace("卷", ""), q["num"]),
                "年份": a.year, "卷型": paper["name"],
                "试卷": paper["full"].replace("{year}", str(a.year)),
                "题型": q["type"], "分值": q["score"], "题号": q["num"],
                "题干": q["stem"], "选项": q["opts"], "答案": q["ans"], "解析": q["exp"],
                "模块": "", "专题": "", "知识点": "",
                "含表格": "|---" in q["stem"] or "|---" in q["opts"],
                "含插图": "{{IMG:" in q["stem"] or "{{IMG:" in q["opts"],
                "来源文件": key,
            }
            if zj:
                # 组卷网独有：真实难度系数与平台标准知识点标签
                rec["平台难度"] = float(q["zj_diff"]) if q["zj_diff"] else 0.0
                rec["平台知识点"] = q["zj_kp"]
            all_q.append(rec)
    json.dump(all_q, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%-10s%5s%5s%5s%5s%6s%6s%7s" % ("卷种", "题数", "单选", "多选", "非选", "缺答", "缺析", "分值"))
    for r in rep:
        print("%-10s%5d%5d%5d%5d%6d%6d%7s" % r)
    print("\n合计 %d 题 → %s" % (len(all_q), a.out))


# ---------------------------------------------------------------- enrich

def _band(cfg, p):
    band = "压轴"
    for name, th in (cfg.get("difficulty", {}).get("bands") or []):
        if p >= th:
            return name
    return band


def _difficulty(cfg, q):
    d = cfg.get("difficulty", {})
    base = d.get("base", {})
    fix = d.get("score_fix", {})
    total = float(base.get(q["题型"], 10.0))
    notes = ["题型基线 %.0f" % total]
    if q["题型"] != cfg["types"][-1]:
        sc = q["分值"] or 0
        fx = fix.get(str(sc), 0)
        total += fx
        if fx:
            notes.append("分值%d分 %+d" % (sc, fx))
    else:
        nsub = len(re.findall(r"（[1-9]）", q["题干"])) or len(re.findall(r"（[1-9]）", q["答案"]))
        if nsub > 3:
            fx = min(6.0, round((nsub - 3) * 0.9, 1))
            total += fx
            notes.append("%d个小问 +%.1f" % (nsub, fx))
        else:
            notes.append("%d个小问" % max(nsub, 1))
        if re.search(r"实验思路|实验设计|预期结果|遗传图解|写出.*理由|概率|推断|探究", q["题干"]):
            total += 2.0
            notes.append("含设计或推理要求 +2")
    total = max(5.0, min(20.0, total))
    p = round(max(0.10, min(0.95, 0.95 - 0.0533 * (total - 5))), 2)
    return total, p, _band(cfg, p), "；".join(notes)


def cmd_enrich(a):
    cfg = load_cfg(a.subject, a.year)
    qs = json.load(open(a.q, encoding="utf-8"))
    for q in qs:
        # 图片清单必须覆盖全部字段：题干/选项/答案/解析
        # （只扫前三段会漏掉只出现在解析里的图，后续无法出【图N】也传不上图床）
        imgs = []
        for part in (q["题干"], q["选项"], q["答案"], q["解析"]):
            for f in IMG.findall(part or ""):
                # .wmf/.emf 是 Word 内嵌的空白微图（十几像素），不是真题插图
                if os.path.splitext(f)[1].lower() in JUNK_EXT:
                    continue
                if f not in imgs:
                    imgs.append(f)
        q["图片"] = imgs
        if imgs:
            q["含插图"] = True
        total, p, band, note = _difficulty(cfg, q)
        q["难度分"] = total
        # 难度值始终用公式估值：它连续、可排序、可与历史库逐年比。
        # 平台的「难度系数」实测只有 0.4 / 0.65 / 0.85 这类档位代表值（同档同值），
        # 2022 全国甲卷 12 题全 0.65 就是这么来的——拿它当连续值会让整卷并列，
        # 排序和坡度分析全部失真。所以平台值只用来定档，不写进「难度值」。
        q["难度值"] = p
        q["档位"] = band
        plat = float(q.get("平台难度") or 0)
        if plat > 0:
            pband = _band(cfg, plat)
            q["平台档位"] = pband
            # 两套档位不一致＝平台与公式看法不同，这正是要人工复核的题，check 会单列
            q["档位偏差"] = 0 if pband == band else 1
            q["判据"] = note + " → 难度值%.2f 属「%s」；平台标注 %.2f 属「%s」%s" % (
                p, band, plat, pband, "（档位不一致，建议复核）" if q["档位偏差"] else "")
        else:
            q["判据"] = note + " → 难度值%.2f" % p
    json.dump(qs, open(a.q, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    import collections
    print("题目 %d；含图 %d 题；图片 %d 张；表 %d 题"
          % (len(qs), sum(1 for q in qs if q["含插图"]),
             sum(len(q["图片"]) for q in qs), sum(1 for q in qs if q["含表格"])))
    bd = collections.Counter(q["档位"] for q in qs)
    print("档位 " + "  ".join("%s %d" % (k, bd[k]) for k in ("易", "中", "难", "压轴")))
    print("难度值 %.2f ~ %.2f，均值 %.2f"
          % (min(q["难度值"] for q in qs), max(q["难度值"] for q in qs),
             sum(q["难度值"] for q in qs) / len(qs)))
    marked = [q for q in qs if q.get("平台难度")]
    if marked:
        print("平台难度已标注 %d/%d 题；与公式档位不一致 %d 题"
              % (len(marked), len(qs), sum(1 for q in marked if q.get("档位偏差"))))


# ---------------------------------------------------------------- kp

def cmd_kp(a):
    cfg = load_cfg(a.subject, a.year)
    rules = cfg.get("kp_rules") or {}
    qs = json.load(open(a.q, encoding="utf-8"))
    draft, dim = [], []
    for q in qs:
        text = (q["题干"] or "") + (q["选项"] or "") + (q["答案"] or "") + (q["解析"] or "")
        scored = []
        for topic, r in rules.items():
            s = sum(text.count(k) * 4 for k in r.get("strong", []))
            s += sum(text.count(k) for k in r.get("weak", []))
            if s:
                scored.append((s, topic))
        scored.sort(reverse=True)
        if not scored:
            draft.append({"题目ID": q["题目ID"], "模块": "", "专题": "", "知识点": "", "候选": []})
            dim.append((q["题目ID"], "无命中"))
            continue
        top = scored[0]
        second = scored[1][0] if len(scored) > 1 else 0
        draft.append({"题目ID": q["题目ID"],
                      "模块": rules[top[1]]["module"], "专题": top[1],
                      "知识点": "", "候选": [t for _, t in scored[:3]]})
        if second and top[0] < second * 1.5:
            dim.append((q["题目ID"], "%s(%d) vs %s(%d)" % (top[1], top[0], scored[1][1], second)))
    json.dump(draft, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("预标注 %d 题 → %s" % (len(draft), a.out))
    print("无命中 %d 题；前二接近（需重点复核）%d 题"
          % (sum(1 for _, r in dim if "无命中" in r), sum(1 for _, r in dim if "无命中" not in r)))
    for pid, why in dim[:15]:
        print("   %-18s %s" % (pid, why))


# ---------------------------------------------------------------- fixup

def cmd_fixup(a):
    """批量修补纯文本类缺陷：化学式下标、半角空括号、选项缺句点、半角小问号"""
    cfg = load_cfg(a.subject, a.year)
    rules = cfg.get("fixup") or {}
    subs = rules.get("subscripts") or {}
    qs = json.load(open(a.q, encoding="utf-8"))
    stat = {"下标": 0, "括号": 0, "句点": 0, "小问": 0}
    sub_pat = None
    if subs:
        keys = sorted(subs, key=len, reverse=True)
        sub_pat = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(k) for k in keys)
                             + r")(?![A-Za-z0-9])")

    for q in qs:
        for field in ("题干", "选项", "答案", "解析"):
            s = q.get(field)
            if not s:
                continue
            orig = s
            if sub_pat:
                for _ in range(3):          # 处理嵌套，如 H2CO3 里再含 CO2
                    s2 = sub_pat.sub(lambda m: subs[m.group(1)], s)
                    if s2 == s:
                        break
                    s = s2
            if a.brackets:
                s = re.sub(r"\(\s*\)", "（　）", s)
            if a.subq_parens:
                # 小问序号统一全角：组卷网导出的是 (1)(2)，与学科网（1）（2）口径不同
                # 用前后都不是字母数字做保护，避免动到 Ca(OH)2 这类化学式
                s = re.sub(r"(?<![A-Za-z0-9])\((\d{1,2})\)", r"（\1）", s)
            if field == "选项" and a.option_dot:
                s = re.sub(r"(?m)^([A-D])\s+(?=\S)", r"\1．", s)
                s = re.sub(r"(?<=\t)([A-D])\s+(?=\S)", r"\1．", s)
            if s != orig:
                stat["下标"] += 1 if sub_pat else 0
                q[field] = s

    json.dump(qs, open(a.q, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dump = json.dumps(qs, ensure_ascii=False)
    left = sub_pat.findall(dump) if sub_pat else []
    print("已处理字段 %d 处；剩余裸写化学式 %d 处 %s"
          % (sum(stat.values()) or 0, len(left), sorted(set(left))[:6]))
    print("残留半角空括号 %d 处" % len(re.findall(r"\(\s*\)", dump)))


# ---------------------------------------------------------------- img-align

def cmd_img_align(a):
    """把学科网高清图按题号挂回组卷网记录

    组卷网导出的插图是压缩图（190px 级），学科网原卷 docx 里的图才是清晰的。
    两边的图都按题内出现顺序编号，所以「同题第 i 张 ↔ 同题第 i 张」是最稳的对齐，
    不做图像内容比对（裁切/重排会让比对误判）。
    """
    qs = json.load(open(a.q, encoding="utf-8"))
    base = {}
    for b in json.load(open(a.base, encoding="utf-8")):
        base[b["题目ID"]] = b

    def seq_of(rec):
        out = []
        for part in ("题干", "选项", "答案", "解析"):
            for f in IMG.findall(rec.get(part) or ""):
                if f not in out and os.path.splitext(f)[1].lower() not in JUNK_EXT:
                    out.append(f)
        return out

    same = diff = miss = copied = 0
    problems = []
    for q in qs:
        zjm = seq_of(q)
        if not zjm:
            continue
        bq = base.get(q["题目ID"])
        if not bq:
            miss += 1
            problems.append(q["题目ID"] + " 基线无此题")
            continue
        bm = [f for f in (bq.get("图片") or [])
              if os.path.splitext(f)[1].lower() not in JUNK_EXT]
        if len(zjm) != len(bm):
            diff += 1
            problems.append("%s 图数 %d≠%d" % (q["题目ID"], len(zjm), len(bm)))
            continue
        mapping = {}
        for i, zf in enumerate(zjm):
            bf = bm[i]
            if a.copy:
                newn = "x_" + bf
                src = os.path.join(a.base_images or "", q["来源文件"], bf)
                dst = os.path.join(a.images, q["来源文件"], newn)
                if os.path.isfile(src):
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    copied += 1
                    mapping[zf] = newn
                else:
                    problems.append("%s 缺图文件 %s" % (q["题目ID"], src))
                    mapping[zf] = bf
            else:
                mapping[zf] = bf
        for part in ("题干", "选项", "答案", "解析"):
            q[part] = IMG.sub(lambda m: "{{IMG:%s}}" % mapping.get(m.group(1), m.group(1)),
                              q.get(part) or "")
        same += 1

    json.dump(qs, open(a.q, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("对齐成功 %d 题；图数不一致 %d 题；基线缺题 %d 题" % (same, diff, miss))
    if a.copy:
        print("复制高清图 %d 张" % copied)
    for p in problems[:15]:
        print("   " + p)
    if len(problems) > 15:
        print("   …… 另有 %d 条" % (len(problems) - 15))


# ---------------------------------------------------------------- zj-collect

def cmd_zj_collect(a):
    """把组卷网「试卷下载」导出的 docx 收集成 convert 要的目录结构

    组卷网没有批量导出，只能逐卷下载；下载件的文件名虽然不统一
    （「2022年高考全国甲卷生物真题」「2022年新高考福建生物高考真题」…），
    但都能靠卷种名认出来。这里按卷种建「2022年高考<卷种>生物真题/」文件夹，
    并把 docx 改名成标准形式，后面 convert 就能直接吃。
    """
    cfg = load_cfg(a.subject, a.year)
    keys = sorted(cfg.get("papers") or {}, key=len, reverse=True)
    alias = cfg.get("zj_alias") or {}
    src_dirs = [d for d in (a.src or "").split(os.pathsep) if d]
    if not src_dirs:
        src_dirs = [os.path.expanduser("~/Downloads")]
    files = []
    for d in src_dirs:
        if os.path.isdir(d):
            # 递归扫一层也扫：下载件有时被浏览器放进子目录，只扫顶层会静默 0 套
            files.extend(glob.glob(os.path.join(d, "**", "*.docx"), recursive=True))
    files = [f for f in files if str(a.year) in os.path.basename(f)]

    def pick(name):
        base = os.path.basename(name)
        for k, v in alias.items():
            if k in base:
                return v
        # 浙江分两场，必须靠月份区分，否则会互相顶掉
        if "浙江" in base:
            if "1月" in base:
                return "1月浙江"
            if "6月" in base:
                return "6月浙江"
        for k in keys:
            if k in base:
                return k
        return None

    hits, skipped = {}, []
    for f in sorted(files):
        k = pick(f)
        if not k:
            skipped.append(f)
            continue
        if k in hits:
            skipped.append("%s（重复卷种 %s，保留先出现的）" % (f, k))
            continue
        hits[k] = f

    os.makedirs(a.out, exist_ok=True)
    short = cfg.get("short", "")
    for k, f in sorted(hits.items()):
        folder = os.path.join(a.out, "%d年高考%s%s真题" % (a.year, k, short))
        os.makedirs(folder, exist_ok=True)
        dst = os.path.join(folder, "%d年高考%s%s真题.docx" % (a.year, k, short))
        if os.path.abspath(f) != os.path.abspath(dst):
            shutil.copy2(f, dst)
    have = set(hits)
    want = set(cfg.get("zj_expect") or [k for k in keys if k in cfg.get("structure", {})])
    print("收集 %d 套卷 → %s" % (len(hits), a.out))
    for k in sorted(have):
        print("   %-10s %s" % (k, os.path.basename(hits[k])))
    missing = sorted(want - have)
    if missing:
        print("\n仍缺 %d 套：%s" % (len(missing), "、".join(missing)))
    if skipped:
        print("\n未采用 %d 个文件：" % len(skipped))
        for s in skipped[:12]:
            print("   " + os.path.basename(s))


# ---------------------------------------------------------------- check

BARE = re.compile(r"(?<![A-Za-z])(CO2|H2O|O2|Na\+|K\+|Ca2\+|Cl-|NH4\+|NO3-|SO42-)(?![0-9A-Za-z])")


def cmd_check(a):
    qs = json.load(open(a.q, encoding="utf-8"))
    import collections
    dump = json.dumps(qs, ensure_ascii=False)
    problems = []
    warns = []

    ids = [q["题目ID"] for q in qs]
    if len(set(ids)) != len(ids):
        problems.append("题目ID 重复 %d 个" % (len(ids) - len(set(ids))))
    if a.rendered and "{{IMG" in dump:
        bad = [q["题目ID"] for q in qs if "{{IMG" in json.dumps(q, ensure_ascii=False)]
        problems.append("已渲染数据里残留 {{IMG}} 占位 %d 题：%s" % (len(bad), bad[:5]))
    bare = BARE.findall(dump)
    if bare:
        problems.append("裸写化学式 %d 处：%s" % (len(bare), collections.Counter(bare).most_common(5)))
    if re.search(r"\(\s*\)", dump):
        problems.append("存在半角空括号（应为全角「（）」）")
    noans = [q["题目ID"] for q in qs if not q["答案"]]
    noexp = [q["题目ID"] for q in qs if not q["解析"]]
    if noans:
        problems.append("缺答案 %d 题：%s" % (len(noans), noans[:5]))
    if noexp:
        problems.append("缺解析 %d 题：%s" % (len(noexp), noexp[:5]))
    if any(q["模块"] for q in qs):
        nokp = [q["题目ID"] for q in qs if not (q["模块"] and q["专题"] and q["知识点"])]
        if nokp:
            problems.append("知识点未填 %d 题：%s" % (len(nokp), nokp[:5]))

    platform_qs = [q for q in qs if any(k in q for k in ("平台难度", "平台知识点", "平台档位", "档位偏差"))]
    if platform_qs:
        bad = [q["题目ID"] for q in platform_qs if "平台难度" in q and not (0 < float(q.get("平台难度") or 0) <= 1)]
        if bad:
            problems.append("平台难度缺失或越界 %d 题：%s" % (len(bad), bad[:5]))
        nkp = [q["题目ID"] for q in platform_qs if "平台知识点" in q and not q["平台知识点"]]
        if nkp:
            problems.append("平台知识点为空 %d 题：%s" % (len(nkp), nkp[:5]))
        # 平台难度是档位代表值，整卷同值属正常（2022 全国甲卷 12 题全 0.65），
        # 但意味着这一卷没有逐题区分度，只是提醒、不算缺陷。
        for vol in dict.fromkeys(q["卷型"] for q in platform_qs):
            vals = {round(float(q.get("平台难度") or 0), 2)
                    for q in platform_qs if q["卷型"] == vol and q.get("平台难度")}
            if len(vals) == 1:
                warns.append("%s 平台难度整卷同值 %.2f，逐题区分依赖公式估值"
                             % (vol, vals.pop()))
        dev = [q["题目ID"] for q in platform_qs if q.get("档位偏差")]
        if dev:
            warns.append("平台与公式档位不一致 %d 题（建议人工复核）：%s"
                         % (len(dev), "、".join(dev[:6])))

    # 题号连续性
    for vol in dict.fromkeys(q["卷型"] for q in qs):
        ns = sorted(int(q["题号"]) for q in qs if q["卷型"] == vol)
        miss = [i for i in range(1, max(ns) + 1) if i not in ns]
        dup = [k for k, v in collections.Counter(ns).items() if v > 1]
        if miss or dup:
            problems.append("%s 题号不连续：缺 %s 重 %s" % (vol, miss, dup))

    # 图号与图片清单对应：兼容两种形态
    #   未入库的 JSON —— 正文是 {{IMG:xxx}}
    #   库里导出的   —— 正文已替换为【图N】
    for q in qs:
        text = "".join(q.get(k) or "" for k in ("题干", "选项", "答案", "解析"))
        listed = q.get("图片") or []
        raw = [f for f in IMG.findall(text)
               if os.path.splitext(f)[1].lower() not in JUNK_EXT]
        ns = [int(x) for x in re.findall(r"【图(\d+)】", text)]
        if raw:
            miss = [f for f in set(raw) if f not in listed]
            if miss:
                problems.append("%s 正文引用了未列入清单的图 %s" % (q["题目ID"], miss))
            if len(set(raw)) != len(listed):
                problems.append("%s 正文引用 %d 张、清单 %d 张，数量不符"
                                % (q["题目ID"], len(set(raw)), len(listed)))
        elif ns:
            if sorted(set(ns)) != list(range(1, max(ns) + 1)):
                problems.append("%s 图号跳号 %s" % (q["题目ID"], sorted(set(ns))))
            if max(ns) != len(listed):
                problems.append("%s 最大图号 %d 与清单 %d 张不符"
                                % (q["题目ID"], max(ns), len(listed)))
        elif listed:
            problems.append("%s 有图清单但正文无任何图片引用" % q["题目ID"])

    print("题目 %d；含图 %d 题；图片 %d 张"
          % (len(qs), sum(1 for q in qs if q["含插图"]), sum(len(q.get("图片") or []) for q in qs)))
    if warns:
        print("\n%d 条提醒（不影响入库）：" % len(warns))
        for w in warns:
            print("  · " + str(w))
    if problems:
        print("\n发现 %d 类问题：" % len(problems))
        for p in problems:
            print("  - " + str(p))
        sys.exit(1)
    print("\n质检通过：无占位残留、无缺答缺析、题号连续、图号对应")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="高考真题年度建库 · 本地处理链路")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("extract", help="解压 zip 并整理目录")
    p.add_argument("--src", required=True, help="zip 所在目录")
    p.add_argument("--out", required=True, help="试卷根目录")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True, help="学科配置 json 路径")
    p.add_argument("--pattern", default="{year}年高考(.+?){short}真题",
                   help="zip 内 docx 文件名的卷种识别正则")
    p.set_defaults(func=cmd_extract)

    p = sub.add_parser("convert", help="docx -> markdown")
    p.add_argument("--src", required=True)
    p.add_argument("--md", required=True)
    p.add_argument("--images", required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True)
    p.set_defaults(func=cmd_convert)

    p = sub.add_parser("fiximg", help="图片压缩")
    p.add_argument("--images", required=True)
    p.add_argument("--max-w", type=int, default=1200)
    p.add_argument("--max-h", type=int, default=1400)
    p.add_argument("--quality", type=int, default=82)
    p.set_defaults(func=cmd_fiximg)

    p = sub.add_parser("parse", help="md -> 题目 JSON")
    p.add_argument("--md", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True)
    p.add_argument("--src", choices=["xkw", "zujuan"], default="xkw",
                   help="xkw=学科网解析版（默认）；zujuan=组卷网试卷下载导出的 docx")
    p.set_defaults(func=cmd_parse)

    p = sub.add_parser("enrich", help="图片清单 + 难度")
    p.add_argument("--q", required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True)
    p.set_defaults(func=cmd_enrich)

    p = sub.add_parser("kp", help="知识点预标注")
    p.add_argument("--q", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True)
    p.set_defaults(func=cmd_kp)

    p = sub.add_parser("fixup", help="修补化学式下标 / 半角空括号 / 选项缺句点")
    p.add_argument("--q", required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True)
    p.add_argument("--no-brackets", dest="brackets", action="store_false", default=True,
                   help="不处理半角空括号（默认处理）")
    p.add_argument("--no-option-dot", dest="option_dot", action="store_false", default=True,
                   help="不补选项句点（默认补全）")
    p.add_argument("--no-subq-parens", dest="subq_parens", action="store_false", default=True,
                   help="不把小问序号 (1) 统一成（1）（默认统一）")
    p.set_defaults(func=cmd_fixup)

    p = sub.add_parser("img-align", help="按题号把学科网高清图挂回组卷网记录")
    p.add_argument("--q", required=True, help="组卷网解析出的 JSON（就地改写）")
    p.add_argument("--base", required=True, help="学科网基线 JSON（提供 图片 字段）")
    p.add_argument("--images", default="", help="目标图片目录")
    p.add_argument("--base-images", default="", help="学科网图片根目录")
    p.add_argument("--copy", action="store_true", help="实际复制高清图并改名为 x_ 前缀")
    p.set_defaults(func=cmd_img_align)

    p = sub.add_parser("zj-collect", help="收集组卷网下载的 docx 并整理成 convert 目录")
    p.add_argument("--src", default="", help="docx 所在目录，多个用分号隔开；默认 ~/Downloads")
    p.add_argument("--out", required=True, help="整理后的试卷根目录")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True)
    p.set_defaults(func=cmd_zj_collect)

    p = sub.add_parser("check", help="全量质检")
    p.add_argument("--q", required=True)
    p.add_argument("--rendered", action="store_true",
                   help="数据已做【图N】替换时加上；入库前的 JSON 保持未渲染，不加")
    p.set_defaults(func=cmd_check)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
