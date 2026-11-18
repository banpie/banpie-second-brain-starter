#!/usr/bin/env python3
"""把虚构样例里的日期整体平移，让样例看起来就发生在“最近”。

用法（在第二大脑文件夹里运行）：
    python3 工具/平移样例日期.py            # 平移到以今天为基准
    python3 工具/平移样例日期.py --check    # 只显示要平移几天，不改文件

规则：
- 只改开头属性里有 `sample: true` 的笔记，真实笔记一律不碰。
- 基准日记在 `我/关于我.md` 的 `about_sample_anchor`，平移后改成今天，所以重复运行是安全的。
- 笔记里所有 YYYY-MM-DD 形式的日期都加上同样的天数（含正文里的记录日期）。
- 年份是 1900 的生日（只知道月日）不改。
没有 Python 的电脑，AI 可以按同样规则手工修改。
"""
import datetime as dt
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ABOUT = ROOT / "我" / "关于我.md"
DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
ANCHOR = re.compile(r"^about_sample_anchor:\s*(\d{4}-\d{2}-\d{2})\s*$", re.M)


def is_sample(text: str) -> bool:
    if not text.startswith("---"):
        return False
    head = text.split("---", 2)[1]
    return re.search(r"^sample:\s*true\s*$", head, re.M) is not None


def main() -> int:
    about = ABOUT.read_text(encoding="utf-8")
    m = ANCHOR.search(about)
    if not m:
        print("没找到样例基准日（about_sample_anchor），可能样例已经删掉了，不用平移。")
        return 0
    anchor = dt.date.fromisoformat(m.group(1))
    today = dt.date.today()
    shift = (today - anchor).days
    print(f"样例基准日 {anchor}，今天 {today}，平移 {shift} 天。")
    if shift == 0 or "--check" in sys.argv:
        return 0

    def bump(mm: re.Match) -> str:
        if mm.group(1) == "1900":
            return mm.group(0)
        try:
            d = dt.date(int(mm.group(1)), int(mm.group(2)), int(mm.group(3)))
        except ValueError:
            return mm.group(0)
        return (d + dt.timedelta(days=shift)).isoformat()

    changed = 0
    for path in sorted(ROOT.rglob("*.md")):
        if any(part.startswith(".") for part in path.relative_to(ROOT).parts):
            continue
        text = path.read_text(encoding="utf-8")
        if not is_sample(text):
            continue
        new = DATE.sub(bump, text)
        if path == ABOUT:
            new = ANCHOR.sub(f"about_sample_anchor: {today.isoformat()}", new)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1
    print(f"改了 {changed} 篇样例笔记。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
