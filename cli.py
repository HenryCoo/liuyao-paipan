# -*- coding: utf-8 -*-
"""liuyao-unified 命令行入口。

示例：
  python cli.py --method coin --seed 42
  python cli.py --method manual --cnts 2,1,3,2,1,2 --when "2026-07-19 15:00"
  python cli.py --method hexcode --bits 011010 --moving 4,5,6 --json out.json
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from liuyao_core import cast, render_text


def _parse_ints(text: str):
    return [int(p) for p in text.replace("，", ",").replace(" ", "").split(",") if p]


def main():
    ap = argparse.ArgumentParser(prog="liuyao", description="六爻排盘（divicast 内核 + 双历法校验）")
    ap.add_argument("--method", default="coin", choices=["coin", "manual", "lines", "hexcode"])
    ap.add_argument("--when", default=None, help="起卦时间 YYYY-MM-DD HH:MM（默认当前）")
    ap.add_argument("--seed", type=int, default=None, help="coin 方式随机种子（可复现）")
    ap.add_argument("--cnts", default=None, help="manual：摇卦结果 0-3 ×6（初→上）")
    ap.add_argument("--lines", default=None, help="lines：六爻数值 6/7/8/9 ×6（初→上）")
    ap.add_argument("--bits", default=None, help="hexcode：6位 0/1（初爻在前）")
    ap.add_argument("--moving", default=None, help="hexcode：动爻位置 1-6（逗号分隔）")
    ap.add_argument("--calendar", default="tyme4py", choices=["tyme4py", "lunar_python"], help="主历法")
    ap.add_argument("--late-zi-same-day", action="store_true", help="晚子时日柱按当日")
    ap.add_argument("--json", default=None, help="将标准 JSON 写入指定文件")
    ap.add_argument("--json-only", action="store_true", help="只输出 JSON 到 stdout")
    args = ap.parse_args()

    when = None
    if args.when:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                when = datetime.datetime.strptime(args.when, fmt)
                break
            except ValueError:
                continue
        if when is None:
            ap.error("时间格式应为 YYYY-MM-DD HH:MM")

    kwargs = {"when": when, "calendar": args.calendar, "late_zi_same_day": args.late_zi_same_day}
    if args.method == "coin":
        kwargs["seed"] = args.seed
    elif args.method == "manual":
        if not args.cnts:
            ap.error("manual 方式需要 --cnts 2,1,3,2,1,2")
        kwargs["cnts"] = _parse_ints(args.cnts)
    elif args.method == "lines":
        if not args.lines:
            ap.error("lines 方式需要 --lines 8,7,9,8,7,8")
        kwargs["lines"] = _parse_ints(args.lines)
    elif args.method == "hexcode":
        if not args.bits:
            ap.error("hexcode 方式需要 --bits 011010")
        kwargs["bits"] = args.bits.strip()
        kwargs["moving"] = _parse_ints(args.moving) if args.moving else []

    result = cast(args.method, **kwargs)

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(result.to_json_dict(), f, ensure_ascii=False, indent=2)
        print(f"JSON 已写入 {args.json}", file=sys.stderr)

    if args.json_only:
        print(json.dumps(result.to_json_dict(), ensure_ascii=False, indent=2))
    else:
        for w in result.meta["warnings"]:
            print(f"[历法校验] {w}", file=sys.stderr)
        print(render_text(result))


if __name__ == "__main__":
    main()
