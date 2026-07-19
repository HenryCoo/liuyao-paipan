# -*- coding: utf-8 -*-
"""
双历法四柱引擎与交叉校验。

设计来源：yaomancy/liuyao-engine 的「确定性 + 交叉校验」理念——
任何依赖历法的排盘结果，都必须能被第二套独立历法库复核。

- tyme4py      ：divicast 内置历法（晚子时日柱按次日换）
- lunar_python ：独立历法库，支持 setSect 切换晚子时流派
"""
from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from divicast.entities.ganzhi import Dizhi, Tiangan
from divicast.sixline.divinatory_symbol import Bazi, Ganzhi, create_bazi as _tyme4py_bazi

__all__ = ["PillarReport", "compute_pillars", "bazi_from_names"]

_PILLAR_LABELS = ("年柱", "月柱", "日柱", "时柱")


def _mk_ganzhi(gz: str) -> Ganzhi:
    return Ganzhi(Tiangan[gz[0]], Dizhi[gz[1]])


def bazi_from_names(year: str, month: str, day: str, hour: str) -> Bazi:
    """由干支名称构造 divicast 的 Bazi 对象（用于注入排盘内核）。"""
    return Bazi(_mk_ganzhi(year), _mk_ganzhi(month), _mk_ganzhi(day), _mk_ganzhi(hour))


def _tyme4py_pillars(dt: datetime.datetime) -> Tuple[str, str, str, str]:
    bz = _tyme4py_bazi(dt)
    return (str(bz.year), str(bz.month), str(bz.day), str(bz.bihour))


def _lunar_python_pillars(dt: datetime.datetime, late_zi_same_day: bool) -> Tuple[str, str, str, str]:
    from lunar_python import Solar

    lunar = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second).getLunar()
    ec = lunar.getEightChar()
    # sect=1: 晚子时(23点后)日柱算次日；sect=2: 算当日
    ec.setSect(2 if late_zi_same_day else 1)
    return (ec.getYear(), ec.getMonth(), ec.getDay(), ec.getTime())


@dataclass
class PillarReport:
    """双历法对拍报告。"""

    time: str
    tyme4py: Tuple[str, str, str, str]
    lunar_python: Tuple[str, str, str, str]
    consistent: bool
    warnings: List[str] = field(default_factory=list)
    chosen: Tuple[str, str, str, str] = ("", "", "", "")
    chosen_bazi: Optional[Bazi] = None

    def to_dict(self) -> dict:
        return {
            "primary_chosen": list(self.chosen),
            "tyme4py": list(self.tyme4py),
            "lunar_python": list(self.lunar_python),
            "consistent": self.consistent,
        }


def compute_pillars(
    dt: datetime.datetime,
    primary: str = "tyme4py",
    late_zi_same_day: bool = False,
) -> PillarReport:
    """
    计算四柱并双历法对拍。

    :param primary: 主历法，"tyme4py" 或 "lunar_python"，不一致时以它为准排盘
    :param late_zi_same_day: True 时晚子时日柱按当日（子正换日流派），仅影响 lunar_python 侧
    """
    if dt.tzinfo is not None:
        raise ValueError("请传入已归一化的 naive datetime（本库不做时区/真太阳时换算）")
    if primary not in ("tyme4py", "lunar_python"):
        raise ValueError("primary 只能是 'tyme4py' 或 'lunar_python'")

    t = _tyme4py_pillars(dt)
    lp = _lunar_python_pillars(dt, late_zi_same_day)

    warnings: List[str] = []
    consistent = t == lp
    if not consistent:
        diffs = [
            f"{_PILLAR_LABELS[i]}: tyme4py={t[i]} / lunar_python={lp[i]}"
            for i in range(4)
            if t[i] != lp[i]
        ]
        warnings.append("双历法四柱不一致 → " + "；".join(diffs))
        if dt.hour == 23:
            warnings.append(
                "当前为晚子时(23:00-24:00)，日柱存在「子初换日 / 子正换日」流派分歧，"
                "可用 late_zi_same_day 参数或切换主历法来对齐师承。"
            )
        else:
            warnings.append("不一致可能因紧邻节气交界（精确到分钟），建议核对节气精确时刻与真太阳时。")

    chosen = t if primary == "tyme4py" else lp
    return PillarReport(
        time=dt.strftime("%Y-%m-%d %H:%M:%S"),
        tyme4py=t,
        lunar_python=lp,
        consistent=consistent,
        warnings=warnings,
        chosen=chosen,
        chosen_bazi=bazi_from_names(*chosen),
    )
