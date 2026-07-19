# -*- coding: utf-8 -*-
"""
排盘渲染层：HTML（Gradio 用）与纯文本。

风格：古朴神秘 · 深棕黑底 · 古铜金 · 朱砂红。
"""
from __future__ import annotations

from typing import Optional

from divicast.sixline import plain_draw_divination

from .engine import CastResult

# 六冲对照（用于月破判断）
_CHONG = {
    "子": "午", "午": "子", "丑": "未", "未": "丑",
    "寅": "申", "申": "寅", "卯": "酉", "酉": "卯",
    "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳",
}


def render_text(result: CastResult) -> str:
    """终端纯文本排盘。"""
    return plain_draw_divination(result.symbol)


def _line_bar(line: str) -> str:
    """爻象 → 可视横条。⚊ 阳 / ⚋ 阴。"""
    if line == "⚊":
        return '<span class="yao-bar yao-yang"></span>'
    return '<span class="yao-bar yao-yin"><i></i><i></i></span>'


def _badges(yao: dict, kongwang: str, yuejian: str) -> str:
    out = []
    if yao.get("is_subject"):
        out.append('<b class="bdg shi">世</b>')
    if yao.get("is_object"):
        out.append('<b class="bdg ying">应</b>')
    if yao.get("is_changed"):
        out.append('<b class="bdg dong">动</b>')
    if yao["zhi"] in kongwang:
        out.append('<b class="bdg kong">空</b>')
    if _CHONG.get(yao["zhi"]) == yuejian:
        out.append('<b class="bdg po">破</b>')
    return "".join(out)


def render_html(result: CastResult) -> str:
    s = result.standard
    meta = result.meta
    kongwang = s["kongwang"]
    yuejian = s["yuejian"]

    rows = []
    for i in range(6, 0, -1):  # 上爻 → 初爻
        y = s[f"yao_{i}"]
        o, v = y["origin"], y["variant"]
        fu = ""
        if o.get("fushen"):
            f = o["fushen"]
            fu = f'<div class="fushen">伏 {f["relative"]} {f["gan"]}{f["zhi"]}{f["wuxing"]}</div>'
        rows.append(f"""
        <tr>
          <td class="liushen">{y["liushen"]}</td>
          <td class="yao-info">{fu}<span class="rel">{o["relative"]}</span> {o["gan"]}{o["zhi"]}<span class="wx">{o["wuxing"]}</span></td>
          <td class="bar">{_line_bar(o["line"])}</td>
          <td class="mark">{_badges(o, kongwang, yuejian)}</td>
          <td class="arrow">{'→' if o.get("is_changed") else ''}</td>
          <td class="yao-info var"><span class="rel">{v["relative"]}</span> {v["gan"]}{v["zhi"]}<span class="wx">{v["wuxing"]}</span></td>
          <td class="bar">{_line_bar(v["line"])}</td>
        </tr>""")

    shensha = " · ".join(f'{x["name"]}-{"".join(x["zhi"])}' for x in s["shensha"])
    ben_types = (" " + " ".join(f"[{t}]" for t in s["bengua_type"])) if s["bengua_type"] else ""
    bian_types = (" " + " ".join(f"[{t}]" for t in s["biangua_type"])) if s["biangua_type"] else ""
    coin_map = {0: "老阴", 1: "少阳", 2: "少阴", 3: "老阳"}
    yaogua = " ".join(coin_map[c] for c in s["yaogua"])

    if meta["warnings"]:
        lis = "".join(f"<li>{w}</li>" for w in meta["warnings"])
        warn_html = f'<div class="warn"><b>⚠ 历法校验</b><ul>{lis}</ul></div>'
    else:
        warn_html = '<div class="ok">✓ 双历法（tyme4py / lunar_python）四柱交叉校验一致</div>'

    return f"""
<style>
.lyy {{
    font-family: "Songti SC","SimSun","Noto Serif SC",serif;
    background: linear-gradient(160deg, #1a0f0a 0%, #160d08 100%);
    color: #e8d9b8;
    border-radius: 14px;
    padding: 20px 24px;
    max-width: 880px;
    margin: auto;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3), inset 0 1px 0 rgba(212,168,71,0.1);
    border: 1px solid rgba(74,53,32,0.4);
}}
.lyy .hd {{
    text-align: center;
    border-bottom: 2px solid rgba(212,168,71,0.25);
    padding-bottom: 14px;
    margin-bottom: 16px;
    position: relative;
}}
.lyy .hd::after {{
    content: "";
    display: block;
    width: 60px;
    height: 2px;
    background: linear-gradient(90deg, transparent, #D4A847, transparent);
    margin: 8px auto 0;
}}
.lyy .hd .t1 {{
    font-size: 22px;
    color: #D4A847;
    letter-spacing: 3px;
    font-weight: 600;
    text-shadow: 0 2px 6px rgba(212,168,71,0.15);
}}
.lyy .hd .t2 {{
    font-size: 13px;
    color: #8a7a5c;
    margin-top: 6px;
    letter-spacing: 1px;
}}
.lyy .grid {{
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    font-size: 13px;
    margin-bottom: 14px;
}}
.lyy .grid .cell {{
    background: rgba(36,22,16,0.7);
    border: 1px solid rgba(74,53,32,0.5);
    border-radius: 8px;
    padding: 6px 14px;
    transition: border-color 0.2s;
}}
.lyy .grid .cell:hover {{ border-color: rgba(212,168,71,0.3); }}
.lyy .grid .cell b {{ color: #D4A847; font-weight: 500; margin-right: 2px; }}
.lyy table {{ width: 100%; border-collapse: collapse; margin: 4px 0; }}
.lyy td {{
    padding: 6px 8px;
    border-bottom: 1px solid rgba(58,42,24,0.4);
    vertical-align: middle;
}}
.lyy tr:hover td {{ background: rgba(212,168,71,0.03); }}
.lyy .liushen {{
    color: #b89b5e;
    width: 52px;
    font-size: 13px;
    font-weight: 500;
}}
.lyy .yao-info {{ font-size: 15px; letter-spacing: 0.5px; }}
.lyy .yao-info .rel {{ color: #D4A847; font-weight: 500; }}
.lyy .yao-info .wx {{ color: #7a8a5a; font-size: 13px; margin-left: 3px; }}
.lyy .var {{ color: #a89478; }}
.lyy .fushen {{ font-size: 12px; color: #6a5a40; margin-bottom: 2px; }}
.lyy .bar {{ width: 90px; }}
.yao-bar {{ display: inline-block; width: 72px; height: 10px; border-radius: 3px; }}
.yao-yang {{ background: linear-gradient(90deg, #D4A847, #c9a03a); box-shadow: 0 1px 3px rgba(212,168,71,0.3); }}
.yao-yin {{ display: inline-flex; justify-content: space-between; }}
.yao-yin i {{ width: 30px; height: 10px; background: linear-gradient(90deg, #D4A847, #c9a03a); border-radius: 3px; box-shadow: 0 1px 3px rgba(212,168,71,0.2); }}
.lyy .mark {{ width: 80px; }}
.bdg {{
    display: inline-block;
    font-size: 10px;
    border-radius: 4px;
    padding: 1px 6px;
    margin-right: 3px;
    font-weight: 500;
    letter-spacing: 0.5px;
}}
.bdg.shi {{ background: #1e4a1e; color: #a0e0a0; border: 1px solid #2a6a2a; }}
.bdg.ying {{ background: #4a1e1e; color: #e0a0a0; border: 1px solid #6a2a2a; }}
.bdg.dong {{ background: #5a2000; color: #f0c6a0; border: 1px solid #7a3500; }}
.bdg.kong {{ background: #2a2a2a; color: #aaa; border: 1px solid #4a4a4a; }}
.bdg.po {{ background: #4a3a0a; color: #d9c9a0; border: 1px solid #6a5a1a; }}
.lyy .arrow {{ color: #8B2500; width: 20px; text-align: center; font-weight: bold; }}
.lyy .warn {{
    background: rgba(58,26,16,0.6);
    border: 1px solid rgba(139,37,0,0.4);
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 12px;
    color: #e8b090;
    margin-top: 14px;
    line-height: 1.6;
}}
.lyy .warn ul {{ margin: 4px 0 0; padding-left: 18px; }}
.lyy .ok {{
    background: rgba(20,36,15,0.6);
    border: 1px solid rgba(46,92,46,0.4);
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 12px;
    color: #90c880;
    margin-top: 14px;
}}
.lyy .foot {{
    text-align: center;
    font-size: 11px;
    color: #5a4a30;
    margin-top: 14px;
    letter-spacing: 1px;
    padding-top: 8px;
    border-top: 1px solid rgba(74,53,32,0.3);
}}
</style>
<div class="lyy">
  <div class="hd">
    <div class="t1">{s["guagong"]}宫 · {s["benguaming"]}{ben_types} → {s["bianguaming"]}{bian_types}</div>
    <div class="t2">起卦 {s["time"]} · 摇卦 [{yaogua}]</div>
  </div>
  <div class="grid">
    <div class="cell"><b>干支</b> {s["bazi"]}（空亡 {s["kongwang"]}）</div>
    <div class="cell"><b>月建</b> {s["yuejian"]}　<b>日辰</b> {s["richen"]}</div>
    <div class="cell"><b>卦身</b> {s["guashen"]}</div>
    <div class="cell"><b>神煞</b> {shensha}</div>
  </div>
  <table>{''.join(rows)}</table>
  {warn_html}
  <div class="foot">{meta["engine"]} · 仅供学习与传统文化交流</div>
</div>"""