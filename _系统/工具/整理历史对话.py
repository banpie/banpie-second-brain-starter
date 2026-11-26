#!/usr/bin/env python3
"""把历史 AI 对话整理成好读的摘录，供 AI 从中挑出要记进第二大脑的事。

只读不改原记录；摘录写到一个临时文件夹，用完由 AI 删掉。
不保存图片、附件、工具调用，只留“我说的话”和“AI 的文字回答”。
自动遮住手机号、身份证号（含末位 X）、护照号、银行卡号（含空格/短横线）、
其他长串数字（只留末 4 位）、密码、验证码和常见密钥令牌。

用法（先按搭建流程确认本机可用的 Python 命令；Mac 用 python3，Windows 用 python 或 py -3）：
    <Python> _系统/工具/整理历史对话.py codex --count             # 先只报数：多少段、在哪些文件夹、什么时间，不写任何文件
    <Python> _系统/工具/整理历史对话.py codex                     # 本机 Codex 的历史
    <Python> _系统/工具/整理历史对话.py claude-code               # 本机 Claude Code / Claude 桌面端 Code 的历史
    <Python> _系统/工具/整理历史对话.py workbuddy                 # 本机 WorkBuddy 的历史
    <Python> _系统/工具/整理历史对话.py chatgpt  <导出包或 conversations.json>
    <Python> _系统/工具/整理历史对话.py claude-web <导出包或 conversations.json>
可选参数：
    --path <文件夹>   不用默认位置时指定历史记录所在文件夹
    --days 90         只看最近多少天（默认 90）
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
SECOND_BRAIN = pathlib.Path(__file__).resolve().parent.parent.parent
BASE_OUT = pathlib.Path(tempfile.gettempdir()) / "第二大脑-历史摘录"
MAX_CHARS = 1500

# 敏感信息脱敏规则（按先专后泛顺序执行）
# 中文关键词（支持“密码是：xxx”“验证码123456”“登录密码abc123”“密码 123456”等，不误伤纯中文句子）
CN_SECRET_KW = re.compile(
    r"(密码|口令|验证码|密钥|令牌)((?:\s*(?:是|为)\s*)?[:：=]\s*|\s*(?:是|为)\s*|\s*)([!-~]{4,})"
)
# 英文关键词带明确赋值符号（password: xxx / token=xxx）
EN_SECRET_ASSIGN = re.compile(
    r"\b(password|passwd|pwd|api[_-]?key|token|secret|access[_-]?key|cookie)(\s*[:：=]\s*)([!-~]{4,})",
    re.I,
)
# 英文关键词空格分隔：仅当后接词包含数字或特殊符号时遮挡（避免误伤 password reset / secret message / cookie policy）
EN_SECRET_SPACE = re.compile(
    r"\b(password|passwd|pwd|api[_-]?key|token|secret|access[_-]?key|cookie)(\s+)((?=[!-~]*[\d@#$%^&*_!+-])[!-~]{4,})",
    re.I,
)
SECRETS = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}"
    r"|AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_-]{30,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r"|Bearer\s+[A-Za-z0-9._-]{16,})"
)
# 18 位身份证号（支持末位 X/x）
ID_CARD = re.compile(r"(?<![0-9A-Za-z])(\d{14})(\d{3}[0-9Xx])(?![0-9A-Za-z])")
# 带空格或短横线分隔的银行卡号（13-19 位数字，支持单/多空格或短横线）
SPACED_CARD = re.compile(r"(?<![0-9A-Za-z])(?:\d{4}[ -]+){2,4}\d{3,4}(?![0-9A-Za-z])")
# 11 位中国大陆手机号（连续或 3-4-4 分隔）
CN_MOBILE = re.compile(r"(?<![0-9A-Za-z])(1[3-9]\d)[ -]*(\d{4})[ -]*(\d{4})(?![0-9A-Za-z])")
# 中国普通护照号（E/G 开头共 9 位，避免误伤 S10001234 类序列号；带“护照”语境时也覆盖 D/S/P）
CN_PASSPORT_CTX = re.compile(r"(护照(?:号|号码)?\s*(?:[:：=]|是|为)?\s*)([EGDSP][A-Z0-9]\d{3})(\d{4})(?![0-9A-Za-z])")
CN_PASSPORT = re.compile(r"(?<![0-9A-Za-z])([EG][A-Z0-9]\d{3})(\d{4})(?![0-9A-Za-z])")
# 其他长串证件/卡/保单号（至少 12 位含 8 个以上前导数字，只留末 4 位）
LONG_NUM = re.compile(r"(?<![0-9A-Za-z])([0-9A-Za-z]{8,})([0-9]{4})(?![0-9A-Za-z])")

NOISE = re.compile(
    r"^\s*(<[a-z_-]+[ >]|# AGENTS\.md|<environment_context|<user_instructions|<system-reminder|<command-)",
    re.I,
)


def clean(text: str) -> str:
    def mask_spaced_card(m: re.Match) -> str:
        digits = re.sub(r"[^0-9]", "", m.group(0))
        if not (13 <= len(digits) <= 19):
            return m.group(0)
        return "*" * (len(digits) - 4) + digits[-4:]

    def mask_long(m: re.Match) -> str:
        body = m.group(1)
        if sum(ch.isdigit() for ch in body) < 8:  # 普通单词、日期、金额不遮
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
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "……（后面省略）"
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


LOCAL = {"codex": (from_codex, "*.jsonl"), "claude-code": (from_claude_code, "*.jsonl"), "workbuddy": (from_workbuddy, "*.jsonl")}
NAMES = {"codex": "Codex", "claude-code": "Claude Code", "workbuddy": "WorkBuddy", "chatgpt": "ChatGPT 网页版", "claude-web": "Claude 网页版"}


def main() -> int:
    ap = argparse.ArgumentParser(description="整理历史 AI 对话为摘录")
    ap.add_argument("source", nargs="?", choices=sorted(NAMES))
    ap.add_argument("export", nargs="?", help="网页版导出包（zip）或 conversations.json")
    ap.add_argument("--path")
    ap.add_argument("--days", type=int, default=90)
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
        ap.error("要写来源，例如 codex、claude-code、workbuddy")
    # 上次中途断了留下的旧摘录（超过 1 天），先清掉
    if BASE_OUT.exists():
        for sub in BASE_OUT.iterdir():
            if (dt.datetime.now().timestamp() - sub.stat().st_mtime) > 86400:
                shutil.rmtree(sub, ignore_errors=True) if sub.is_dir() else sub.unlink()

    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days)
    skip = str(pathlib.Path(args.skip).resolve())

    if args.source in LOCAL:
        parser, pattern = LOCAL[args.source]
        root = pathlib.Path(args.path).expanduser() if args.path else DEFAULT_DIRS[args.source]
        if not root.exists():
            print(f"没找到 {NAMES[args.source]} 的历史记录（{root}）。这台电脑可能没用过它，或者它放在别处。")
            return 1
        convs = (parser(p) for p in sorted(root.rglob(pattern)))
    else:
        src = args.export or args.path
        if not src:
            print("网页版要先导出数据，再把导出包的位置告诉我。")
            return 1
        data = load_export(pathlib.Path(src).expanduser())
        convs = from_chatgpt(data) if args.source == "chatgpt" else from_claude_web(data)

    out = pathlib.Path(args.out).expanduser() if args.out else BASE_OUT / args.source
    if not args.count:
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.md"):
            old.unlink()
    folders = Counter()
    first = last = None

    kept = skipped_old = skipped_self = 0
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
        title = conv["title"] or next(t for r, t in turns if r == "user")[:30].replace("\n", " ")
        lines = [f"# {title}", "", f"- 来源：{NAMES[args.source]}", f"- 日期：{day}"]
        if conv["cwd"]:
            lines.append(f"- 当时所在文件夹：{conv['cwd']}")
        lines.append("")
        for role, text in turns:
            lines.append(("**我**：" if role == "user" else "**AI**：") + text)
            lines.append("")
        safe = re.sub(r'[\\/:*?"<>|\n]', "_", title)[:40]
        (out / f"{day}_{kept:04d}_{safe}.md").write_text("\n".join(lines), encoding="utf-8")

    py_cmd = pathlib.Path(sys.executable).name or "python"
    if args.count:
        print(f"最近 {args.days} 天共 {kept} 段对话（{first or '?'} 到 {last or '?'}），按当时所在文件夹：")
        for folder, n in folders.most_common(20):
            print(f"  {n:4d} 段  {folder}")
        if len(folders) > 20:
            print(f"  ……还有 {len(folders) - 20} 个文件夹")
        print("没有写任何文件。可以用 --only <关键词> 只看某几个文件夹，用 --days 30 缩短时间。")
        return 0
    print(f"整理了 {kept} 段对话（最近 {args.days} 天），放在：{out}")
    if skipped_old:
        print(f"更早的 {skipped_old} 段没整理；要看更早的，把 --days 调大（例如 --days {max(365, args.days * 2)}）。")
    if skipped_self:
        print(f"在第二大脑文件夹里进行的 {skipped_self} 段已跳过。")
    print(f"用完请运行：{py_cmd} _系统/工具/整理历史对话.py --clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
