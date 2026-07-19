# -*- coding: utf-8 -*-
"""
排盘渲染层：HTML（Gradio 用）与纯文本。

风格：明亮中国风 · 宣纸暖白 · 朱砂红 · 古铜金。
"""
from __future__ import annotations

from divicast.sixline import plain_draw_divination

from .engine import CastResult

_CHONG = {
    "子": "午", "午": "子", "丑": "未", "未": "丑",
    "寅": "申", "申": "寅", "卯": "酉", "酉": "卯",
    "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳",
}


def render_text(result: CastResult) -> str:
    return plain_draw_divination(result.symbol)


def _line_bar(line: str) -> str:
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
    for i in range(6, 0, -1):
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
    font-family: "Songti SC","SimSun","Noto Serif SC","KaiTi",serif;
    background: linear-gradient(170deg, #FFFDF9 0%, #FFF8F0 50%, #FEF6EC 100%);
    color: #3C2415;
    border-radius: 14px;
    padding: 22px 26px;
    max-width: 880px;
    margin: auto;
    box-shadow: 0 2px 16px rgba(139,115,85,0.10), inset 0 1px 0 rgba(255,255,255,0.8);
    border: 1px solid #E0D5C5;
}}
.lyy .hd {{
    text-align: center;
    border-bottom: 2px solid #D4C4B0;
    padding-bottom: 14px;
    margin-bottom: 18px;
    position: relative;
}}
.lyy .hd::after {{
    content: "";
    display: block;
    width: 60px; height: 2px;
    background: linear-gradient(90deg, transparent, #B8402A, transparent);
    margin: 10px auto 0;
}}
.lyy .hd .t1 {{
    font-size: 22px;
    color: #8B2500;
    letter-spacing: 3px;
    font-weight: 700;
}}
.lyy .hd .t2 {{
    font-size: 13px;
    color: #8B7355;
    margin-top: 6px;
    letter-spacing: 1px;
}}
.lyy .grid {{
    display: flex; gap: 10px; flex-wrap: wrap;
    font-size: 13px; margin-bottom: 16px;
}}
.lyy .grid .cell {{
    background: #FFFBF6;
    border: 1px solid #E0D5C5;
    border-radius: 8px;
    padding: 6px 14px;
    transition: border-color 0.2s, box-shadow 0.2s;
}}
.lyy .grid .cell:hover {{
    border-color: #B8402A;
    box-shadow: 0 1px 4px rgba(184,64,42,0.08);
}}
.lyy .grid .cell b {{ color: #8B2500; font-weight: 600; margin-right: 3px; }}
.lyy table {{ width: 100%; border-collapse: collapse; margin: 4px 0; }}
.lyy td {{
    padding: 6px 8px;
    border-bottom: 1px solid #E8DDD0;
    vertical-align: middle;
}}
.lyy tr:hover td {{ background: #FFF8F0; }}
.lyy .liushen {{
    color: #8B4513;
    width: 52px;
    font-size: 13px;
    font-weight: 600;
}}
.lyy .yao-info {{ font-size: 15px; letter-spacing: 0.5px; }}
.lyy .yao-info .rel {{ color: #B8402A; font-weight: 600; }}
.lyy .yao-info .wx {{ color: #5C4033; font-size: 13px; margin-left: 3px; opacity: 0.8; }}
.lyy .var {{ opacity: 0.7; }}
.lyy .fushen {{ font-size: 12px; color: #8B7355; margin-bottom: 2px; font-style: italic; }}
.lyy .bar {{ width: 90px; }}
.yao-bar {{ display: inline-block; width: 72px; height: 10px; border-radius: 4px; }}
.yao-yang {{
    background: linear-gradient(90deg, #8B2500, #A0522D);
    box-shadow: 0 1px 2px rgba(139,37,0,0.2);
}}
.yao-yin {{ display: inline-flex; justify-content: space-between; }}
.yao-yin i {{
    width: 30px; height: 10px;
    background: linear-gradient(90deg, #8B2500, #A0522D);
    border-radius: 4px;
    box-shadow: 0 1px 2px rgba(139,37,0,0.15);
}}
.lyy .mark {{ width: 80px; }}
.bdg {{
    display: inline-block; font-size: 10px; border-radius: 4px;
    padding: 1px 6px; margin-right: 3px;
    font-weight: 600; letter-spacing: 0.5px;
}}
.bdg.shi {{ background: #E8F5E9; color: #2E7D32; border: 1px solid #A5D6A7; }}
.bdg.ying {{ background: #FFEBEE; color: #C62828; border: 1px solid #EF9A9A; }}
.bdg.dong {{ background: #FFF3E0; color: #E65100; border: 1px solid #FFCC80; }}
.bdg.kong {{ background: #ECEFF1; color: #607D8B; border: 1px solid #B0BEC5; }}
.bdg.po {{ background: #FFF8E1; color: #F57F17; border: 1px solid #FFE082; }}
.lyy .arrow {{ color: #C62828; width: 20px; text-align: center; font-weight: bold; font-size: 16px; }}
.lyy .warn {{
    background: #FFF8E1;
    border: 1px solid #FFCC80;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 12px;
    color: #E65100;
    margin-top: 16px;
    line-height: 1.6;
}}
.lyy .warn ul {{ margin: 4px 0 0; padding-left: 18px; }}
.lyy .ok {{
    background: #E8F5E9;
    border: 1px solid #A5D6A7;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 12px;
    color: #2E7D32;
    margin-top: 16px;
}}
.lyy .foot {{
    text-align: center;
    font-size: 11px;
    color: #8B7355;
    margin-top: 16px;
    letter-spacing: 1px;
    padding-top: 10px;
    border-top: 1px solid #E0D5C5;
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
