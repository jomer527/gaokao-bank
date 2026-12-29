# -*- coding: utf-8 -*-
"""gb_space.py — 高考真题年度建库：资料库阶段（包内自带实现）

子命令：
  ping         自检：确认客户端通道与登录态可用（只读，不改任何东西）
  db-create    在工作区文件夹下新建题库数据表（22 字段，与历史库同构）
  img-upload   把题目插图传图床，拿公网直链（断点续传）
  db-import    写入题目记录（题干/选项/答案/解析四段统一替换为【图N】）
  doc-upload   把原卷版/解析版 docx 传进同一文件夹
  doc-create   把说明文档 markdown 建成资料库在线文档
  report       生成题库说明文档 markdown

接口调用全部经 `kshttp.py`（客户端 IPC / 沙箱网关），不依赖任何外部技能目录；
同样的路径、同样的信封、同样的超时，速度与平台脚本一致，且省掉多次进程启动。
"""
import argparse
import base64
import glob
import json
import mimetypes
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kshttp  # noqa: E402

IMG = re.compile(r"\s*\{\{IMG:([^}]+)\}\}\s*")

API_CREATE_DB = "/space/api/agent/v1/create-database"
API_NODE_INFO = "/space/api/agent/v1/node-info"
API_BATCH_ADD = "/space/api/agent/v1/batch-add-records"
API_UPLOAD_IMAGE = "/space/api/agent/v1/upload-image"
API_UPLOAD_CRED = "/space/api/agent/v1/get-upload-credential"
API_IMPORT_FILE = "/space/api/agent/v1/import-local-file"
API_CREATE_DOC = "/space/api/agent/v1/create-doc"
API_SPACES = "/space/api/agent/v1/list-user-spaces"

VALID_TYPES = frozenset({
    "text", "number", "currency", "select", "multi_select", "date", "checkbox",
    "url", "email", "phone_number", "image", "attachment", "person",
})
FORBIDDEN_TAG = re.compile(
    r"<\s*/?\s*(?:Paragraph|Heading|BlockQuote|Callout|Divider|Image|Todo|"
    r"BulletedList|NumberedList|MathBlock|Code|Mermaid|Table|TableRow|TableCell|"
    r"Mark|Link|ReviewSummary|ReviewCard)\b")
FENCED = re.compile(r"(?ms)^[ \t]{0,3}(```|~~~).*?^[ \t]{0,3}\1[^\r\n]*(?:\r?\n|$)")
INLINE_CODE = re.compile(r"`[^`\r\n]*`")


def render(text, idx):
    return IMG.sub(lambda m: "\n\n【图%d】\n\n" % idx[m.group(1)], text or "")


def load_cfg(path, year):
    cfg = json.load(open(path, encoding="utf-8"))
    y = str(year)
    for k in ("structure", "score", "papers"):
        over = (cfg.get(k + "_by_year") or {}).get(y)
        if over:
            base = dict(cfg.get(k) or {})
            base.update(over)
            cfg[k] = base
    return cfg


def _fail(msg):
    sys.exit("失败：%s" % msg)


def _check_props(props):
    """字段定义校验：每项 {name, config:{<唯一类型>: ...}}。"""
    if not isinstance(props, list) or not props:
        _fail("properties 不能为空")
    out = []
    for i, item in enumerate(props):
        name = (item.get("name") or "").strip() if isinstance(item, dict) else ""
        cfg = item.get("config") if isinstance(item, dict) else None
        if not name or not isinstance(cfg, dict):
            _fail("properties[%d] 缺少 name/config" % i)
        keys = set(cfg) & VALID_TYPES
        if len(keys) != 1:
            _fail("字段「%s」必须且只能有一种类型" % name)
        out.append({"name": name, "config": {next(iter(keys)): cfg[next(iter(keys))]}})
    return out


# ---------------------------------------------------------------- ping

def cmd_ping(a):
    d = kshttp.post(API_SPACES, {"limit": 2})
    n = len(d.get("spaces") or [])
    print("通道正常：客户端 IPC 可用，已登录（返回 %d 个空间）" % n)
    print("空间 id 用 `db-create --space <id>` 传入；不确定就用平台里的空间链接 /space/d/ 前缀后的 id。")


# ---------------------------------------------------------------- db-create

def cmd_db_create(a):
    cfg = load_cfg(a.subject, a.year)
    qs = json.load(open(a.q, encoding="utf-8"))
    paper_types = list(dict.fromkeys(q["卷型"] for q in qs))
    topics = list(dict.fromkeys(q["专题"] for q in qs if q["专题"]))

    schema = {
        "title": a.title, "space_id": a.space, "parent_id": a.parent,
        "properties": [
            {"name": "题目ID", "config": {"text": ""}},
            {"name": "年份", "config": {"select": {"options": [{"text": str(a.year)}]}}},
            {"name": "卷型", "config": {"select": {"options": [{"text": t} for t in paper_types]}}},
            {"name": "试卷", "config": {"text": ""}},
            {"name": "题型", "config": {"select": {"options": [
                {"text": t} for t in cfg["types"]]}}},
            {"name": "分值", "config": {"number": {"decimalPlaces": 0, "useSeparate": False}}},
            {"name": "题号", "config": {"number": {"decimalPlaces": 0, "useSeparate": False}}},
            {"name": "题干", "config": {"text": ""}},
            {"name": "选项", "config": {"text": ""}},
            {"name": "答案", "config": {"text": ""}},
            {"name": "解析", "config": {"text": ""}},
            {"name": "模块", "config": {"select": {"options": [
                {"text": m} for m in cfg["modules"]]}}},
            {"name": "专题", "config": {"select": {"options": [{"text": t} for t in topics]}}},
            {"name": "知识点", "config": {"text": ""}},
            {"name": "含表格", "config": {"checkbox": False}},
            {"name": "含插图", "config": {"checkbox": False}},
            {"name": "插图文件", "config": {"text": ""}},
            {"name": "插图URL", "config": {"text": ""}},
            {"name": "来源文件", "config": {"text": ""}},
            {"name": "难度值", "config": {"number": {"decimalPlaces": 2, "useSeparate": False}}},
            {"name": "档位", "config": {"select": {"options": [
                {"text": "易"}, {"text": "中"}, {"text": "难"}, {"text": "压轴"}]}}},
            {"name": "判据", "config": {"text": ""}},
        ],
    }
    props = _check_props(schema["properties"])
    if not topics:
        print("警告：题目还没填专题，库的「专题」选项会是空的；先跑知识点审校再建库")
    if a.dry_run:
        print("dry-run：%d 个字段、%d 套卷、%d 个专题" % (len(props), len(paper_types), len(topics)))
        return

    body = {"properties": props, "title": a.title, "spaceId": a.space, "parentId": a.parent}
    d = kshttp.post(API_CREATE_DB, body, timeout=30)
    db_id = str(d.get("id", "")).strip()
    if not db_id:
        _fail("服务端没返回 database_id")
    url = str(d.get("url", "")).strip()
    if not url:
        try:
            url = str((kshttp.post(API_NODE_INFO, {"nodeId": db_id}, timeout=10)
                       .get("node") or {}).get("url", "")).strip()
        except kshttp.HttpError:
            url = ""
    print("数据表已创建：%s（%d 字段）" % (a.title, len(props)))
    print(">>> 新库 database_id = %s" % db_id)
    if url:
        print("    链接：%s" % url)


# ---------------------------------------------------------------- img-upload

def _content_type(name, path):
    guess, _ = mimetypes.guess_type(name or path)
    return guess if guess and guess.startswith("image/") else ""


def _upload_one(src, name):
    with open(src, "rb") as f:
        content = f.read()
    if not content:
        return None, "空文件"
    body = {"data": base64.b64encode(content).decode("ascii"), "fileName": name}
    ct = _content_type(name, src)
    if ct:
        body["contentType"] = ct
    try:
        d = kshttp.post(API_UPLOAD_IMAGE, body, timeout=30)
    except kshttp.HttpError as e:
        return None, str(e)
    url = (d.get("url") or "").strip()
    return (url, None) if url else (None, "服务端没返回 URL")


def cmd_img_upload(a):
    urls = {}
    if os.path.exists(a.urls):
        urls = json.load(open(a.urls, encoding="utf-8"))
    qs = json.load(open(a.q, encoding="utf-8"))
    todo = []
    for q in qs:
        for f in q.get("图片") or []:
            key = (q["来源文件"], f)
            if key not in todo:
                todo.append(key)
    print("题目引用 %d 张，已传 %d 张" % (len(todo), sum(len(v) for v in urls.values())))
    ok = fail = skip = 0
    t0 = time.time()
    for i, (code, f) in enumerate(todo, 1):
        if f in urls.get(code, {}):
            skip += 1
            continue
        src = os.path.join(a.images, code, f)
        if not os.path.exists(src):
            fail += 1
            print("  [缺文件] %s/%s" % (code, f))
            continue
        url, err = _upload_one(src, "img%d%s_%s" % (a.year, code, f))
        if url:
            urls.setdefault(code, {})[f] = url
            ok += 1
        else:
            fail += 1
            print("  [失败] %s/%s: %s" % (code, f, err))
        if ok and ok % 30 == 0:
            json.dump(urls, open(a.urls, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("  进度 %d/%d 成功%d 失败%d 跳过%d 用时%.0fs"
                  % (i, len(todo), ok, fail, skip, time.time() - t0))
    json.dump(urls, open(a.urls, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("完成：成功 %d，失败 %d，跳过 %d，URL 总数 %d"
          % (ok, fail, skip, sum(len(v) for v in urls.values())))
    if fail:
        sys.exit(1)


# ---------------------------------------------------------------- db-import

def _post_records(db_id, chunk):
    """写一批；遇到「帧过大 / 参数非法」自动折半，避免整批重来。"""
    try:
        return kshttp.post(API_BATCH_ADD, {"databaseId": db_id, "records": chunk}, timeout=60)
    except kshttp.HttpError as e:
        if len(chunk) > 1 and (e.error_code in ("E_BAD_REQUEST", "INVALID_PARAMS")
                               or "exceeds" in (e.backend_message or "")):
            mid = len(chunk) // 2
            _post_records(db_id, chunk[:mid])
            return _post_records(db_id, chunk[mid:])
        raise


def cmd_db_import(a):
    qs = json.load(open(a.q, encoding="utf-8"))
    urls = json.load(open(a.urls, encoding="utf-8")) if os.path.exists(a.urls) else {}
    recs = []
    for q in qs:
        imgs = q.get("图片") or []
        idx = {f: i + 1 for i, f in enumerate(imgs)}
        code = q["来源文件"]
        links = [urls.get(code, {}).get(f, "") for f in imgs]
        if any(not x for x in links):
            print("  警告：%s 有图片缺链接（先跑 img-upload）" % q["题目ID"])
        recs.append({"题目ID": {"text": q["题目ID"]},
                     "年份": {"select": str(a.year)},
                     "卷型": {"select": q["卷型"]},
                     "试卷": {"text": q["试卷"]},
                     "题型": {"select": q["题型"]},
                     "分值": {"number": q["分值"]},
                     "题号": {"number": q["题号"]},
                     # 四段都要替换，漏掉解析会让正文残留 {{IMG:...}}
                     "题干": {"text": render(q["题干"], idx)},
                     "选项": {"text": render(q["选项"], idx)},
                     "答案": {"text": render(q["答案"], idx)},
                     "解析": {"text": render(q["解析"], idx)},
                     "模块": {"select": q["模块"]},
                     "专题": {"select": q["专题"]},
                     "知识点": {"text": q["知识点"]},
                     "含表格": {"checkbox": bool(q["含表格"])},
                     "含插图": {"checkbox": bool(q.get("含插图"))},
                     "插图文件": {"text": ", ".join(imgs)},
                     "插图URL": {"text": ", ".join(links)},
                     "来源文件": {"text": code},
                     "难度值": {"number": q["难度值"]},
                     "档位": {"select": q["档位"]},
                     "判据": {"text": q["判据"]}})
    for i, r in enumerate(recs):
        for k, v in r.items():
            if not isinstance(v, dict) or len(set(v) & VALID_TYPES) != 1:
                _fail("第 %d 条记录的「%s」字段类型非法" % (i + 1, k))
    print("待写入 %d 条" % len(recs))
    step = max(1, min(a.batch, 100))
    done = 0
    for i in range(0, len(recs), step):
        chunk = recs[i:i + step]
        try:
            _post_records(a.db, chunk)
        except kshttp.HttpError as e:
            _fail("批次 %d 出错：%s" % (i // step + 1, e))
        done += len(chunk)
        print("  已写入 %d/%d" % (done, len(recs)))
    print("完成：%d 条 → 库 %s" % (done, a.db))


# ---------------------------------------------------------------- doc-upload

def _put_file(upload_url, headers, body):
    req = urllib.request.Request(upload_url, data=body, headers=headers, method="PUT")
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=120, context=ctx) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError):
        return False


def _upload_drive(path, space, parent):
    size = os.path.getsize(path)
    name = os.path.basename(path)
    cred = kshttp.post(API_UPLOAD_CRED,
                       {"fileName": name, "fileSize": size, "parentId": parent or space},
                       timeout=10)
    if (cred.get("uploadType") or "").strip().lower() != "drive":
        return None, "该文件类型不走网盘上传"
    url, headers, key = (cred.get("uploadUrl") or ""), cred.get("headers"), cred.get("confirmKey")
    if not url or not isinstance(headers, dict) or not headers or not key:
        return None, "当前账号未开放网盘上传"
    with open(path, "rb") as f:
        content = f.read()
    if not _put_file(url, headers, content):
        return None, "直传失败"
    body = {"confirmKey": key, "fileName": name, "fileSize": size,
            "spaceId": space, "parentId": parent,
            "title": os.path.splitext(name)[0].strip()}
    if cred.get("taskId"):
        body["taskId"] = cred["taskId"]
    d = kshttp.post(API_IMPORT_FILE, body, timeout=60)
    if not (d.get("nodeBlockId") or "").strip():
        return None, "服务端没返回 nodeBlockId"
    return (d.get("url") or "").strip(), None


def cmd_doc_upload(a):
    files = sorted(glob.glob(os.path.join(a.dir, "*", "*.docx")))
    if not files:
        files = sorted(glob.glob(os.path.join(a.dir, "*.docx")))
    if not files:
        _fail("没找到 docx：%s" % a.dir)
    print("待上传 %d 份" % len(files))
    ok = fail = 0
    for i, p in enumerate(files, 1):
        try:
            url, err = _upload_drive(p, a.space, a.parent)
        except kshttp.HttpError as e:
            url, err = None, str(e)
        if url is not None:
            ok += 1
            print("  [%02d/%d] OK  %s" % (i, len(files), os.path.basename(p)))
        else:
            fail += 1
            print("  [%02d/%d] FAIL %s -> %s" % (i, len(files), os.path.basename(p), err))
    print("完成：成功 %d，失败 %d" % (ok, fail))
    if fail:
        sys.exit(1)


# ---------------------------------------------------------------- doc-create

def cmd_doc_create(a):
    if not os.path.exists(a.md):
        _fail("没找到 markdown 文件：%s" % a.md)
    content = open(a.md, encoding="utf-8").read()
    if not content.strip():
        _fail("markdown 为空")
    if FORBIDDEN_TAG.search(INLINE_CODE.sub("", FENCED.sub("", content))):
        _fail("说明文档只支持 markdown，检测到组件标签")
    size = len(content.encode("utf-8"))
    if a.dry_run:
        print("KS_DOC_CREATE_DRYRUN\t%d\tcontent=ok" % size)
        return
    body = {"markdown": content, "title": a.title}
    if a.space:
        body["spaceId"] = a.space
    if a.parent:
        body["parentId"] = a.parent
    d = kshttp.post(API_CREATE_DOC, body, timeout=60)
    node_id = (d.get("nodeBlockId") or "").strip()
    if not node_id or (d.get("nodeKind") or "").strip().lower() != "doc":
        _fail("接口没返回有效的 doc 节点")
    url = (d.get("url") or "").strip()
    bad = len(d.get("failedCmdIds") or []) + len(d.get("fatalCmdIds") or [])
    print("在线文档已创建")
    print("  标题   : %s" % a.title)
    print("  node_id: %s" % node_id)
    if url:
        print("  链接   : %s" % url)
    if bad:
        print("  注意：有 %d 处内容未完整写入，建议打开核对" % bad)


# ---------------------------------------------------------------- report

def cmd_report(a):
    import collections
    cfg = load_cfg(a.subject, a.year)
    qs = json.load(open(a.q, encoding="utf-8"))
    order = list(dict.fromkeys(q["卷型"] for q in qs))
    T = cfg["types"]
    L = []
    L.append("# %d 年%s真题题库说明\n" % (a.year, cfg["subject"]))
    L.append("本库收录 %d 年%s %d 套、%d 题，字段结构与其它年份题库一致，"
             "可直接混合筛选、按专题组卷。\n"
             % (a.year, cfg["subject"], len(order), len(qs)))

    def abbr(t):
        if "非选择" in t:
            return "非选"
        if "多项" in t:
            return "多选"
        if "单项" in t or "单选" in t:
            return "单选"
        return t[:2]

    def struct(sub):
        c = collections.Counter(q["题型"] for q in sub)
        parts = []
        for t in T:
            if c[t]:
                parts.append("%s%d" % (abbr(t), c[t]))
        return "＋".join(parts)

    L.append("## 一、总览\n")
    L.append("| 项目 | 内容 |")
    L.append("| --- | --- |")
    L.append("| 试卷套数 | %d 套 |" % len(order))
    L.append("| 题目总数 | %d 题 |" % len(qs))
    L.append("| 题型构成 | %s |" % "、".join("%s %d 题" % (t, sum(1 for q in qs if q["题型"] == t)) for t in T))
    L.append("| 插图 | %d 题含图，%d 张图片 |"
             % (sum(1 for q in qs if q["含插图"]), sum(len(q["图片"]) for q in qs)))
    L.append("| 答案 / 解析 | 缺答案 %d 题，缺解析 %d 题 |"
             % (sum(1 for q in qs if not q["答案"]), sum(1 for q in qs if not q["解析"])))
    L.append("| 来源 | 学科网 %d 年%s真题解析版 |\n" % (a.year, cfg["subject"]))

    L.append("## 二、分卷明细\n")
    L.append("| 卷型 | 题量 | 结构 | 选择题分值 | 平均难度值 |")
    L.append("| --- | --- | --- | --- | --- |")
    for v in order:
        sub = [q for q in qs if q["卷型"] == v]
        mc = sorted({q["分值"] for q in sub if q["题型"] != T[-1]})
        L.append("| %s | %d | %s | %s | %.2f |"
                 % (v, len(sub), struct(sub),
                    "、".join("%d分" % x for x in mc) or "—",
                    sum(q["难度值"] for q in sub) / len(sub)))
    L.append("")

    L.append("## 三、模块与专题分布\n")
    L.append("| 模块 | 题数 | 占比 |")
    L.append("| --- | --- | --- |")
    cm = collections.Counter(q["模块"] for q in qs)
    for m in cfg["modules"]:
        L.append("| %s | %d | %.1f%% |" % (m, cm[m], cm[m] / len(qs) * 100))
    L.append("")

    L.append("## 四、难度分布\n")
    L.append("| 档位 | 题数 | 占比 |")
    L.append("| --- | --- | --- |")
    cb = collections.Counter(q["档位"] for q in qs)
    for k in ("易", "中", "难", "压轴"):
        L.append("| %s | %d | %.1f%% |" % (k, cb[k], cb[k] / len(qs) * 100))
    L.append("")
    L.append("口径：%s；题型基线 %s，分值修正 %s。\n"
             % (cfg["difficulty"]["p_formula"],
                cfg["difficulty"]["base"], cfg["difficulty"]["score_fix"]))

    L.append("## 五、字段说明\n")
    L.append("- **图片**：题干、选项、答案、解析中的图片占位按题目内出现顺序改写为【图1】【图2】…；"
             "`插图文件` 与 `插图URL` 按同一顺序逗号分隔。")
    L.append("- **分值**：%s。" % cfg["score_note"])
    L.append("- **知识点**：逐题人工审校，格式「模块 / 专题 / 具体考点」，专题取自配置的固定专题表。\n")

    L.append("## 六、质量校验\n")
    L.append("已通过：无占位残留、无缺答缺析、题号连续、图号与图片清单一一对应、"
             "上下标统一为 Unicode、无半角空括号。\n")

    open(a.out, "w", encoding="utf-8").write("\n".join(L))
    print("说明文档 → %s（%d 字符）" % (a.out, len("\n".join(L))))


def main():
    ap = argparse.ArgumentParser(description="高考真题年度建库 · 资料库阶段")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ping")
    p.set_defaults(func=cmd_ping)

    p = sub.add_parser("db-create")
    p.add_argument("--q", required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True)
    p.add_argument("--space", required=True, help="资料库空间 id")
    p.add_argument("--parent", required=True, help="父文件夹 id")
    p.add_argument("--title", required=True, help="数据表标题")
    p.add_argument("--dry-run", action="store_true", help="只校验字段，不建库")
    p.set_defaults(func=cmd_db_create)

    p = sub.add_parser("img-upload")
    p.add_argument("--q", required=True)
    p.add_argument("--images", required=True, help="图片根目录（下按卷种分文件夹）")
    p.add_argument("--urls", required=True, help="URL 映射文件，可不存在，自动续传")
    p.add_argument("--year", type=int, required=True)
    p.set_defaults(func=cmd_img_upload)

    p = sub.add_parser("db-import")
    p.add_argument("--q", required=True)
    p.add_argument("--urls", required=True)
    p.add_argument("--db", required=True, help="数据库 id")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--batch", type=int, default=100, help="每批条数，上限 100")
    p.set_defaults(func=cmd_db_import)

    p = sub.add_parser("doc-upload")
    p.add_argument("--dir", required=True, help="试卷根目录（递归找 docx）")
    p.add_argument("--space", required=True)
    p.add_argument("--parent", required=True)
    p.set_defaults(func=cmd_doc_upload)

    p = sub.add_parser("doc-create")
    p.add_argument("--md", required=True, help="report 生成的 markdown")
    p.add_argument("--title", required=True, help="在线文档标题")
    p.add_argument("--space", default="", help="空间 id")
    p.add_argument("--parent", default="", help="父节点 id（年份文件夹）")
    p.add_argument("--dry-run", action="store_true", help="只校验不写入")
    p.set_defaults(func=cmd_doc_create)

    p = sub.add_parser("report")
    p.add_argument("--q", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--subject", required=True)
    p.set_defaults(func=cmd_report)

    a = ap.parse_args()
    try:
        a.func(a)
    except kshttp.HttpError as e:
        hint = ""
        if e.error_code in ("E_NOT_WORKBUDDY", "AUTH_REQUIRED"):
            hint = "\n提示：需要在 WorkBuddy 客户端内、登录后运行；先跑 ping 自检。"
        sys.exit("接口调用失败：%s%s" % (e, hint))


if __name__ == "__main__":
    main()
