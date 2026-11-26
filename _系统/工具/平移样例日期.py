#!/usr/bin/env python3
"""把虚构样例里的日期整体平移，让样例看起来就发生在“最近”。

用法（在第二大脑文件夹里运行；先按搭建流程确认本机可用的 Python 命令，
Mac 用 python3，Windows 用 python 或 py -3，不要直接敲 python3）：
    <Python> _系统/工具/平移样例日期.py            # 平移到以今天为基准，并标记“已初始化”
    <Python> _系统/工具/平移样例日期.py --check    # 只显示要平移几天，不改文件

规则：
- 只改开头属性里有 `样例: true` 的笔记，真实笔记一律不碰。
- 基准日记在 `_系统/工具/样例基准日.txt` 第一行；正式运行后会把第一行改成今天并在第二行写 `已初始化`，所以重复运行是安全的，且能与“刚解压未初始化”明确区分。
- 删掉全部样例时，把 `_系统/工具/样例基准日.txt` 一起删掉。
- 笔记里所有 YYYY-MM-DD 形式的日期都加上同样的天数（含正文里的记录日期）。
- 年份是 1900 或 2000 的仅月日生日不改（1900 仅作常规占位，2000 用于 2 月 29 日）。
没有 Python 的电脑，AI 可以按同样规则手工修改。
"""
import datetime as dt
import pathlib
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
ANCHOR_FILE = ROOT / "_系统" / "工具" / "样例基准日.txt"
DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")


def is_sample(text: str) -> bool:
    if not text.startswith("---"):
        return False
    parts = text.split("---", 2)
    if len(parts) < 3:
        return False
    return re.search(r"^样例:\s*true\s*$", parts[1], re.M) is not None


def main() -> int:
    if not ANCHOR_FILE.exists():
        print("没找到样例基准日，可能样例已经删掉了，不用平移。")
        return 0
    lines = [ln.strip() for ln in ANCHOR_FILE.read_text(encoding="utf-8").splitlines() if ln.strip()]
    anchor = dt.date.fromisoformat(lines[0])
    today = dt.date.today()
    shift = (today - anchor).days
    print(f"样例基准日 {anchor}，今天 {today}，平移 {shift} 天。")
    if "--check" in sys.argv:
        return 0

    def bump(mm: re.Match) -> str:
        if mm.group(1) == "1900" or (mm.group(1) == "2000" and mm.group(2) == "02" and mm.group(3) == "29"):
            return mm.group(0)
        try:
            d = dt.date(int(mm.group(1)), int(mm.group(2)), int(mm.group(3)))
        except ValueError:
            return mm.group(0)
        return (d + dt.timedelta(days=shift)).isoformat()

    changed = 0
    if shift != 0:
        for path in sorted(ROOT.rglob("*.md")):
            if any(part.startswith(".") for part in path.relative_to(ROOT).parts):
                continue
            text = path.read_text(encoding="utf-8")
            if not is_sample(text):
                continue
            new = DATE.sub(bump, text)
            if new != text:
                path.write_text(new, encoding="utf-8")
                changed += 1
    ANCHOR_FILE.write_text(f"{today.isoformat()}\n已初始化\n", encoding="utf-8")
    print(f"改了 {changed} 篇样例笔记，已写入初始化标记。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
