# -*- coding: utf-8 -*-
"""
统一起卦引擎。

整合三家之长：
- 计算内核：wangsquirrel/divicast（纳甲/六亲/世应/六神/伏神/神煞，标准 JSON）
- 历法保障：双历法交叉校验（liuyao-engine 式确定性 + 可复现 seed）
- 交互方式：amanotaiga/liuyao 式多种起卦输入
"""
from __future__ import annotations

import datetime
import random
import secrets
from dataclasses import dataclass
from typing import List, Optional, Sequence

from divicast.sixline import DivinatorySymbol, to_standard_format

from .calendar import PillarReport, compute_pillars

ENGINE_VERSION = "1.0.0"

# 起卦方式
METHOD_COIN = "coin"        # 铜钱摇卦（随机，可用 seed 复现）
METHOD_MANUAL = "manual"    # 手动输入摇卦结果（每爻铜钱字面朝上数 0-3，初爻→上爻）
METHOD_LINES = "lines"      # 手动输入六爻数值（6老阴/7少阳/8少阴/9老阳，初爻→上爻）
METHOD_HEXCODE = "hexcode"  # 卦码（6位 0/1 字符串 + 动爻位置）


@dataclass
class CastResult:
    """一次起卦的完整结果。"""

    symbol: DivinatorySymbol
    pillars: PillarReport
    method: str
    standard: dict  # divicast 标准 JSON（dict 形态）
    meta: dict

    def to_json_dict(self) -> dict:
        """LLM 友好的统一输出：meta + 历法校验 + 标准排盘。"""
        return {
            "meta": self.meta,
            "calendar_check": self.pillars.to_dict(),
            "reading": self.standard,
        }


def _cnts_from_lines(lines: Sequence[int]) -> List[int]:
    """6/7/8/9 → 铜钱字面朝上数。6老阴=0, 7少阳=1, 8少阴=2, 9老阳=3。"""
    mapping = {6: 0, 7: 1, 8: 2, 9: 3}
    try:
        return [mapping[int(x)] for x in lines]
    except KeyError as e:
        raise ValueError(f"六爻数值只能是 6/7/8/9，收到: {e.args[0]}") from None


def _coin_cnts_seeded(seed) -> List[int]:
    """可复现铜钱摇卦。分布与三枚铜钱一致：0/3 各 1/8，1/2 各 3/8。"""
    rng = random.Random(seed)
    return [rng.choice([0, 1, 1, 1, 2, 2, 2, 3]) for _ in range(6)]


def _coin_cnts_secure() -> List[int]:
    """真随机铜钱摇卦（CSPRNG）。"""
    return [bin(secrets.randbelow(8)).count("1") for _ in range(6)]


def cast(
    method: str = METHOD_COIN,
    *,
    cnts: Optional[Sequence[int]] = None,
    lines: Optional[Sequence[int]] = None,
    bits: Optional[str] = None,
    moving: Optional[Sequence[int]] = None,
    seed: Optional[int] = None,
    when: Optional[datetime.datetime] = None,
    calendar: str = "tyme4py",
    late_zi_same_day: bool = False,
) -> CastResult:
    """
    统一起卦入口。

    :param method: coin / manual / lines / hexcode
    :param cnts: manual 方式：每爻铜钱字面朝上数 0-3（初爻→上爻）
    :param lines: lines 方式：六爻数值 6/7/8/9（初爻→上爻）
    :param bits: hexcode 方式：6位 0/1 字符串（初爻在前，1=阳）
    :param moving: hexcode 方式：动爻位置列表（1-6）
    :param seed: coin 方式的可复现随机种子；None 则真随机
    :param when: 起卦时间（naive datetime，默认当前时间）
    :param calendar: 主历法 "tyme4py" / "lunar_python"
    :param late_zi_same_day: 晚子时日柱是否算当日
    """
    dt = when or datetime.datetime.now()

    if method == METHOD_COIN:
        cnts = _coin_cnts_seeded(seed) if seed is not None else _coin_cnts_secure()
    elif method == METHOD_MANUAL:
        if not cnts or len(cnts) != 6 or any(not (0 <= int(c) <= 3) for c in cnts):
            raise ValueError("manual 方式需要 6 个 0-3 的整数（初爻→上爻）")
        cnts = [int(c) for c in cnts]
    elif method == METHOD_LINES:
        if not lines or len(lines) != 6:
            raise ValueError("lines 方式需要 6 个六爻数值（初爻→上爻）")
        cnts = _cnts_from_lines(lines)
    elif method == METHOD_HEXCODE:
        if not bits or len(bits) != 6 or any(b not in "01" for b in bits):
            raise ValueError("hexcode 方式需要 6 位 0/1 字符串（初爻在前）")
        moving_set = set(moving or [])
        cnts = []
        for i, b in enumerate(bits):
            yang = b == "1"
            if (i + 1) in moving_set:
                cnts.append(3 if yang else 0)  # 老阳动 / 老阴动
            else:
                cnts.append(1 if yang else 2)  # 少阳 / 少阴
    else:
        raise ValueError(f"未知起卦方式: {method}")

    report = compute_pillars(dt, primary=calendar, late_zi_same_day=late_zi_same_day)
    symbol = DivinatorySymbol.create(cnts=cnts, now=dt, bazi=report.chosen_bazi)
    std = to_standard_format(symbol)

    meta = {
        "engine": f"liuyao-unified/{ENGINE_VERSION} (core: divicast)",
        "method": method,
        "seed": seed,
        "yaogua_cnts": list(cnts),
        "calendar_primary": calendar,
        "warnings": report.warnings,
    }
    return CastResult(
        symbol=symbol,
        pillars=report,
        method=method,
        standard=std.model_dump(),
        meta=meta,
    )
