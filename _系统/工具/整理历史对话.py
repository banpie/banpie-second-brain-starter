#!/usr/bin/env python3
"""把历史 AI 对话整理成好读的摘录与精简总览，供 AI 一次读完并挑出要记进第二大脑的事。

只读不改原记录；摘录写到一个临时文件夹，用完由 AI 删掉。
不保存图片、附件、工具调用，只留“我说的话”和“AI 的文字回答”。
自动遮住手机号、身份证号（含末位 X）、护照号、银行卡号（含空格/短横线）、
其他长串数字（只留末 4 位）、密码、验证码和常见密钥令牌。

用法（先按搭建流程确认本机可用的 Python 命令；Mac 用 python3，Windows 用 python 或 py -3）：
    <Python> _系统/工具/整理历史对话.py codex --count             # 先只报数：多少段、在哪些文件夹、什么时间，不写任何文件
    <Python> _系统/工具/整理历史对话.py codex                     # 本机 Codex 的历史
    <Python> _系统/工具/整理历史对话.py claude-code               # 本机 Claude Code / Claude 桌面端 Code 的历史
    <Python> _系统/工具/整理历史对话.py workbuddy                 # 本机 WorkBuddy 的历史
    <Python> _系统/工具/整理历史对话.py antigravity               # 本机 Antigravity（含独立版与 T3 Code 里的记录）
    <Python> _系统/工具/整理历史对话.py chatgpt  <导出包或 conversations.json>
    <Python> _系统/工具/整理历史对话.py claude-web <导出包或 conversations.json>
可选参数：
    --path <文件夹>   不用默认位置时指定历史记录所在文件夹
    --days 90         只看最近多少天（默认 90）
    --limit 40        最多整理最近多少段对话进精简总览（默认 40）
    --out <文件夹>    摘录放哪（默认系统临时目录下的“第二大脑-历史摘录/<来源>”，不同来源互不覆盖）
    --skip <文件夹>   跳过在这个文件夹里进行的对话（默认跳过第二大脑自己）
    --only <关键词>   只要“当时所在文件夹”里含这个词的对话（可写多次）
    --count           只报数，不整理
    --clean           删掉整个“第二大脑-历史摘录”文件夹后退出（用完一定要跑一次）
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import zipfile
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HOME = pathlib.Path.home()
DEFAULT_DIRS = {
    "codex": HOME / ".codex" / "sessions",
    "claude-code": HOME / ".claude" / "projects",
    "workbuddy": HOME / ".workbuddy" / "projects",
}
ANTIGRAVITY_SOURCES = [
    ("Antigravity（独立版）", HOME / ".gemini" / "antigravity" / "brain", "*/.system_generated/logs/transcript.jsonl"),
    ("Antigravity（T3 Code）", HOME / ".t3" / "userdata" / "providers" / "antigravity", "*/antigravity-acp/brain/*/.system_generated/logs/transcript.jsonl"),
]
SECOND_BRAIN = pathlib.Path(__file__).resolve().parent.parent.parent
BASE_OUT = pathlib.Path(tempfile.gettempdir()) / "第二大脑-历史摘录"
MAX_CHARS = 1500
DIGEST_MAX_TOTAL = 18000
DIGEST_USER_CHARS = 180
DIGEST_AI_CHARS = 120

# 敏感信息脱敏规则（按先专后泛顺序执行）
CN_SECRET_KW = re.compile(
    r"(密码|口令|验证码|密钥|令牌)((?:\s*(?:是|为)\s*)?[:：=]\s*|\s*(?:是|为)\s*|\s*)([!-~]{4,})"
)
EN_SECRET_ASSIGN = re.compile(
    r"\b(password|passwd|pwd|api[_-]?key|token|secret|access[_-]?key|cookie)(\s*[:：=]\s*)([!-~]{4,})",
    re.I,
)
EN_SECRET_SPACE = re.compile(
    r"\b(password|passwd|pwd|api[_-]?key|token|secret|access[_-]?key|cookie)(\s+)((?=[!-~]*[\d@#$%^&*_!+-])[!-~]{4,})",
    re.I,
)
SECRETS = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}"
    r"|AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_-]{30,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r"|Bearer\s+[A-Za-z0-9._-]{16,})"
)
ID_CARD = re.compile(r"(?<![0-9A-Za-z])(\d{14})(\d{3}[0-9Xx])(?![0-9A-Za-z])")
SPACED_CARD = re.compile(r"(?<![0-9A-Za-z])(?:\d{4}[ -]+){2,4}\d{3,4}(?![0-9A-Za-z])")
CN_MOBILE = re.compile(r"(?<![0-9A-Za-z])(1[3-9]\d)[ -]*(\d{4})[ -]*(\d{4})(?![0-9A-Za-z])")
CN_PASSPORT_CTX = re.compile(r"(护照(?:号|号码)?\s*(?:[:：=]|是|为)?\s*)([EGDSP][A-Z0-9]\d{3})(\d{4})(?![0-9A-Za-z])")
CN_PASSPORT = re.compile(r"(?<![0-9A-Za-z])([EG][A-Z0-9]\d{3})(\d{4})(?![0-9A-Za-z])")
LONG_NUM = re.compile(r"(?<![0-9A-Za-z])([0-9A-Za-z]{8,})([0-9]{4})(?![0-9A-Za-z])")

NOISE = re.compile(
    r"^\s*(<[a-z_-]+[ >]|# AGENTS\.md|<environment_context|<user_instructions|<system-reminder|<command-)",
    re.I,
)
AGY_STRIP_BLOCKS = [
    re.compile(r"<t3_code_instructions>.*?</t3_code_instructions>", re.S | re.I),
    re.compile(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", re.S | re.I),
    re.compile(r"<USER_SETTINGS_CHANGE>.*?</USER_SETTINGS_CHANGE>", re.S | re.I),
    re.compile(r"<runtime_info>.*?</runtime_info>", re.S | re.I),
    re.compile(r"<SYSTEM_MESSAGE>.*?</SYSTEM_MESSAGE>", re.S | re.I),
]
AGY_TAG_WRAP = re.compile(r"</?(?:USER_REQUEST|user_request)>", re.I)


def clean(text: str, limit: int = MAX_CHARS) -> str:
    def mask_spaced_card(m: re.Match) -> str:
        digits = re.sub(r"[^0-9]", "", m.group(0))
        if not (13 <= len(digits) <= 19):
            return m.group(0)
        return "*" * (len(digits) - 4) + digits[-4:]

    def mask_long(m: re.Match) -> str:
        body = m.group(1)
        if sum(ch.isdigit() for ch in body) < 8:
            return m.group(0)
        return "*" * len(body) + m.group(2)

    text = CN_SECRET_KW.sub(lambda m: m.group(1) + m.group(2) + "（已遮住）", text)
    text = EN_SECRET_ASSIGN.sub(lambda m: m.group(1) + m.group(2) + "（已遮住）", text)
    text = EN_SECRET_SPACE.sub(lambda m: m.group(1) + m.group(2) + "（已遮住）", text)
    text = SECRETS.sub("（密钥已遮住）", text)
    text = ID_CARD.sub(lambda m: "*" * 14 + m.group(2), text)
    text = SPACED_CARD.sub(mask_spaced_card, text)
    text = CN_MOBILE.sub(lambda m: "*" * 7 + m.group(3), text)
    text = CN_PASSPORT_CTX.sub(lambda m: m.group(1) + "*" * 5 + m.group(3), text)
    text = CN_PASSPORT.sub(lambda m: "*" * 5 + m.group(2), text)
    text = LONG_NUM.sub(mask_long, text)
    text = text.strip()
    if len(text) > limit:
        text = text[:limit] + "……（后面省略）"
    return text


def is_same_or_under(cwd: str, skip: str) -> bool:
    if not cwd:
        return False
    try:
        resolved = str(pathlib.Path(cwd).resolve())
        skip_resolved = str(pathlib.Path(skip).resolve())
    except OSError:
        resolved = cwd
        skip_resolved = skip
    return resolved == skip_resolved or resolved.startswith(skip_resolved + os.sep)


def parse_time(value):
    if value is None:
        return None
    try:
        if isinstance(value, (int, float)):
            return dt.datetime.fromtimestamp(value / 1000 if value > 1e11 else value, dt.timezone.utc)
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, OSError):
        return None


def texts_of(content, kinds=("text", "input_text", "output_text")):
    if isinstance(content, str):
        return [content]
    out = []
    if isinstance(content, list):
        for part in content:
            if isinstance(part, str):
                out.append(part)
            elif isinstance(part, dict) and part.get("type") in kinds and isinstance(part.get("text"), str):
                out.append(part["text"])
    return out


def read_jsonl(path: pathlib.Path):
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


AGY_USER_INNER = re.compile(r"<user_request>\s*(.*?)\s*(?:</user_request>|<runtime_info>|</USER_REQUEST>|$)", re.S)


def strip_antigravity_user(text: str) -> str:
    m = AGY_USER_INNER.search(text)
    if m:
        text = m.group(1)
    for pat in AGY_STRIP_BLOCKS:
        text = pat.sub("", text)
    text = re.sub(r"<(?:t3_code_instructions|ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|runtime_info|SYSTEM_MESSAGE)>.*", "", text, flags=re.S | re.I)
    text = AGY_TAG_WRAP.sub("", text).strip()
    if text.startswith("[T3 Code: the agent in T3 thread"):
        return ""
    return text


# ---------- 各家格式 ----------

def from_codex(path: pathlib.Path):
    conv = {"title": "", "time": None, "cwd": "", "turns": []}
    for d in read_jsonl(path):
        p = d.get("payload") if isinstance(d.get("payload"), dict) else {}
        if d.get("type") == "session_meta":
            conv["cwd"] = p.get("cwd", "")
            conv["time"] = parse_time(p.get("timestamp") or d.get("timestamp"))
        elif d.get("type") == "response_item" and p.get("type") == "message" and p.get("role") in ("user", "assistant"):
            for t in texts_of(p.get("content")):
                conv["turns"].append((p["role"], t))
    conv["time"] = conv["time"] or parse_time(path.stat().st_mtime)
    return conv


def from_claude_code(path: pathlib.Path):
    conv = {"title": "", "time": None, "cwd": "", "turns": []}
    for d in read_jsonl(path):
        if d.get("type") == "summary" and d.get("summary"):
            conv["title"] = conv["title"] or d["summary"]
        if d.get("type") not in ("user", "assistant") or d.get("isMeta") or d.get("isSidechain"):
            continue
        conv["cwd"] = conv["cwd"] or d.get("cwd", "")
        conv["time"] = conv["time"] or parse_time(d.get("timestamp"))
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        for t in texts_of(msg.get("content"), kinds=("text",)):
            conv["turns"].append((d["type"], t))
    conv["time"] = conv["time"] or parse_time(path.stat().st_mtime)
    return conv


def from_workbuddy(path: pathlib.Path):
    conv = {"title": "", "time": None, "cwd": "", "turns": []}
    for d in read_jsonl(path):
        if d.get("type") == "ai-title" and d.get("aiTitle"):
            conv["title"] = d["aiTitle"]
        if d.get("type") != "message" or d.get("role") not in ("user", "assistant"):
            continue
        conv["cwd"] = conv["cwd"] or d.get("cwd", "")
        conv["time"] = conv["time"] or parse_time(d.get("timestamp"))
        for t in texts_of(d.get("content")):
            conv["turns"].append((d["role"], t))
    conv["time"] = conv["time"] or parse_time(path.stat().st_mtime)
    return conv


def from_antigravity(path: pathlib.Path, label: str = "Antigravity", count_only: bool = False):
    conv = {"title": "", "time": None, "cwd": label, "turns": []}
    src_path = path
    if not count_only:
        full_path = path.with_name("transcript_full.jsonl")
        if full_path.exists():
            src_path = full_path
    for d in read_jsonl(src_path):
        kind = d.get("type")
        if kind == "USER_INPUT" and isinstance(d.get("content"), str):
            conv["time"] = conv["time"] or parse_time(d.get("created_at"))
            cleaned = strip_antigravity_user(d["content"])
            if cleaned:
                conv["turns"].append(("user", cleaned))
                if count_only:
                    break
        elif not count_only and kind == "PLANNER_RESPONSE" and isinstance(d.get("content"), str):
            text = d["content"].strip()
            if text:
                conv["turns"].append(("assistant", text))
    conv["time"] = conv["time"] or parse_time(path.stat().st_mtime)
    return conv


def load_export(path: pathlib.Path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            names = sorted(
                n for n in zf.namelist()
                if pathlib.PurePosixPath(n).name.startswith("conversations") and n.endswith(".json")
            )
            if not names:
                raise SystemExit("压缩包里没找到 conversations.json，确认是不是官方导出包。")
            merged = []
            for n in names:
                part = json.loads(zf.read(n).decode("utf-8"))
                if isinstance(part, list):
                    merged.extend(part)
            return merged
    if path.is_dir():
        files = sorted(path.glob("conversations*.json"))
        if not files:
            raise SystemExit("文件夹里没找到 conversations.json，确认是不是官方导出包解压后的目录。")
        merged = []
        for f in files:
            part = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(part, list):
                merged.extend(part)
        return merged
    return json.loads(path.read_text(encoding="utf-8"))


def from_chatgpt(data):
    for c in data:
        turns = []
        nodes = [n for n in (c.get("mapping") or {}).values() if isinstance(n, dict) and n.get("message")]
        nodes.sort(key=lambda n: n["message"].get("create_time") or 0)
        for n in nodes:
            m = n["message"]
            role = (m.get("author") or {}).get("role")
            content = m.get("content") or {}
            if role not in ("user", "assistant") or content.get("content_type") not in ("text", None):
                continue
            for part in content.get("parts") or []:
                if isinstance(part, str) and part.strip():
                    turns.append((role, part))
        yield {"title": c.get("title") or "", "time": parse_time(c.get("create_time")), "cwd": "", "turns": turns}


def from_claude_web(data):
    for c in data:
        turns = []
        for m in c.get("chat_messages") or []:
            role = "user" if m.get("sender") == "human" else "assistant"
            parts = texts_of(m.get("content"), kinds=("text",)) or [m.get("text") or ""]
            for t in parts:
                if t.strip():
                    turns.append((role, t))
        yield {"title": c.get("name") or "", "time": parse_time(c.get("created_at")), "cwd": "", "turns": turns}


LOCAL = {
    "codex": (from_codex, "*.jsonl"),
    "claude-code": (from_claude_code, "*.jsonl"),
    "workbuddy": (from_workbuddy, "*.jsonl"),
}
NAMES = {
    "codex": "Codex",
    "claude-code": "Claude Code",
    "workbuddy": "WorkBuddy",
    "antigravity": "Antigravity",
    "chatgpt": "ChatGPT 网页版",
    "claude-web": "Claude 网页版",
}


def collect_local_files(source: str, custom_path, mtime_cutoff: float, only_filters=None):
    """快速定位本机记录文件，按修改时间倒序排列并跳过明显超期的旧文件。"""
    entries = []
    if source == "antigravity":
        if custom_path:
            root = pathlib.Path(custom_path).expanduser()
            if not root.exists():
                return None, str(root)
            for p in root.rglob("transcript.jsonl"):
                try:
                    mt = p.stat().st_mtime
                except OSError:
                    continue
                if mt >= mtime_cutoff:
                    entries.append((mt, p, "Antigravity"))
            entries.sort(key=lambda x: x[0], reverse=True)
            return entries, str(root)
        found_any_root = False
        checked = []
        for label, base, pattern in ANTIGRAVITY_SOURCES:
            checked.append(str(base))
            if not base.exists():
                continue
            found_any_root = True
            if only_filters and not any(k in label for k in only_filters):
                continue
            for p in base.glob(pattern):
                try:
                    mt = p.stat().st_mtime
                except OSError:
                    continue
                if mt >= mtime_cutoff:
                    entries.append((mt, p, label))
        if not found_any_root:
            return None, " 或 ".join(checked)
        entries.sort(key=lambda x: x[0], reverse=True)
        return entries, ""

    _, pattern = LOCAL[source]
    root = pathlib.Path(custom_path).expanduser() if custom_path else DEFAULT_DIRS[source]
    if not root.exists():
        return None, str(root)
    for p in root.rglob(pattern):
        try:
            mt = p.stat().st_mtime
        except OSError:
            continue
        if mt >= mtime_cutoff:
            entries.append((mt, p, ""))
    entries.sort(key=lambda x: x[0], reverse=True)
    return entries, str(root)


def one_line(text: str, limit: int) -> str:
    s = re.sub(r"\s+", " ", text).strip()
    if len(s) > limit:
        return s[:limit] + "……"
    return s


def main() -> int:
    ap = argparse.ArgumentParser(description="整理历史 AI 对话为摘录与精简总览")
    ap.add_argument("source", nargs="?", choices=sorted(NAMES))
    ap.add_argument("export", nargs="?", help="网页版导出包（zip）或 conversations.json")
    ap.add_argument("--path")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--out")
    ap.add_argument("--skip", default=str(SECOND_BRAIN))
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--clean", action="store_true")
    args = ap.parse_args()

    if args.clean:
        if BASE_OUT.exists():
            shutil.rmtree(BASE_OUT)
        print("临时整理的聊天摘录已经删掉了。")
        return 0
    if not args.source:
        ap.error("要写来源，例如 codex、claude-code、workbuddy、antigravity")
    if BASE_OUT.exists():
        for sub in BASE_OUT.iterdir():
            if (dt.datetime.now().timestamp() - sub.stat().st_mtime) > 86400:
                shutil.rmtree(sub, ignore_errors=True) if sub.is_dir() else sub.unlink()

    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days)
    mtime_cutoff = (since - dt.timedelta(days=1)).timestamp()
    skip = str(pathlib.Path(args.skip).resolve())

    if args.source in LOCAL or args.source == "antigravity":
        entries, missing_hint = collect_local_files(args.source, args.path, mtime_cutoff, args.only)
        if entries is None:
            print(f"没找到 {NAMES[args.source]} 的历史记录（{missing_hint}）。这台电脑可能没用过它，或者它放在别处。")
            return 1
        if args.source == "antigravity":
            convs = (from_antigravity(p, label, count_only=args.count) for _, p, label in entries)
        else:
            parser, _ = LOCAL[args.source]
            convs = (parser(p) for _, p, _ in entries)
    else:
        src = args.export or args.path
        if not src:
            print("网页版要先导出数据，再把导出包的位置告诉我。")
            return 1
        data = load_export(pathlib.Path(src).expanduser())
        raw = list(from_chatgpt(data) if args.source == "chatgpt" else from_claude_web(data))
        raw.sort(key=lambda c: c["time"].timestamp() if c["time"] else 0, reverse=True)
        convs = iter(raw)

    out = pathlib.Path(args.out).expanduser() if args.out else BASE_OUT / args.source
    if not args.count:
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.md"):
            old.unlink()
    folders = Counter()
    first = last = None
    digest_blocks = []
    digest_chars = 0

    kept = skipped_old = skipped_self = 0
    hit_limit = False
    for conv in convs:
        when = conv["time"]
        if when and when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        if when and when < since:
            skipped_old += 1
            continue
        if is_same_or_under(conv["cwd"], skip):
            skipped_self += 1
            continue
        if args.only and not any(k in (conv["cwd"] or "") for k in args.only):
            continue
        turns = [(r, clean(t)) for r, t in conv["turns"] if t.strip() and not NOISE.match(t)]
        if not any(r == "user" for r, _ in turns):
            continue
        kept += 1
        day = when.astimezone().strftime("%Y-%m-%d") if when else "日期不明"
        if args.count:
            folders[conv["cwd"] or "（没有记录文件夹）"] += 1
            if when:
                first = min(first or day, day)
                last = max(last or day, day)
            continue

        if kept > args.limit:
            hit_limit = True
            break

        title = one_line(conv["title"] or next(t for r, t in turns if r == "user"), 40)
        lines = [f"# {title}", "", f"- 来源：{NAMES[args.source]}", f"- 日期：{day}"]
        if conv["cwd"]:
            lines.append(f"- 当时所在文件夹：{conv['cwd']}")
        lines.append("")
        for role, text in turns:
            lines.append(("**我**：" if role == "user" else "**AI**：") + text)
            lines.append("")
        safe = re.sub(r'[\\/:*?"<>|\n]', "_", title)[:40]
        fname = f"{day}_{kept:04d}_{safe}.md"
        (out / fname).write_text("\n".join(lines), encoding="utf-8")

        # 顺手拼进精简总览（让 AI 一次读完，避免逐个翻文件被截断）
        if digest_chars < DIGEST_MAX_TOTAL:
            u_turns = [one_line(t, DIGEST_USER_CHARS) for r, t in turns if r == "user"][:4]
            a_turns = [one_line(t, DIGEST_AI_CHARS) for r, t in turns if r == "assistant"]
            block = [f"## {kept}. [{day}] {title}"]
            if conv["cwd"]:
                block.append(f"- 位置：{conv['cwd']} | 文件：`{fname}`")
            else:
                block.append(f"- 文件：`{fname}`")
            for u in u_turns:
                block.append(f"- 我：{u}")
            if a_turns:
                block.append(f"- AI末条：{a_turns[-1]}")
            block.append("")
            chunk = "\n".join(block) + "\n"
            if digest_chars + len(chunk) <= DIGEST_MAX_TOTAL:
                digest_blocks.append(chunk)
                digest_chars += len(chunk)

    py_cmd = pathlib.Path(sys.executable).name or "python"
    if args.count:
        print(f"最近 {args.days} 天共 {kept} 段对话（{first or '?'} 到 {last or '?'}），按位置分布：")
        for folder, n in folders.most_common(20):
            print(f"  {n:4d} 段  {folder}")
        if len(folders) > 20:
            print(f"  ……还有 {len(folders) - 20} 个位置")
        print("没有写任何文件。可以用 --only <关键词> 只看某几个位置，用 --days 30 缩短时间。")
        return 0

    written = min(kept, args.limit)
    digest_path = out / "00_精华总览.md"
    more_note = "（已按上限截断，还有更早对话未展开）" if hit_limit else ""
    header = (
        f"# 历史对话精华总览（{NAMES[args.source]}，最近 {args.days} 天）\n\n"
        f"- 已按时间从近到远整理最新 {written} 段{more_note}，本总览收录 {len(digest_blocks)} 段。\n"
        f"- 敏感号码与密钥已自动遮住；如需细看某段，再打开同目录下对应文件。\n\n"
    )
    digest_path.write_text(header + "".join(digest_blocks), encoding="utf-8")

    print(f"整理了最新 {written} 段对话（最近 {args.days} 天），放在：{out}")
    print(f"精简总览（建议 AI 直接先读这一份）：{digest_path}")
    if hit_limit:
        print(f"还有更早的对话未展开；需要时可调大 --limit 或缩小 --days / --only。")
    if skipped_old:
        print(f"更早的 {skipped_old} 段没整理；要看更早的，把 --days 调大（例如 --days {max(365, args.days * 2)}）。")
    if skipped_self:
        print(f"在第二大脑文件夹里进行的 {skipped_self} 段已跳过。")
    print(f"用完请运行：{py_cmd} _系统/工具/整理历史对话.py --clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
