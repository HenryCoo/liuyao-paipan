# -*- coding: utf-8 -*-
"""
排盘渲染层：HTML（Gradio 用）与纯文本。

风格参考 amanotaiga/liuyao：古朴神秘（深棕黑底、古铜金、朱砂红）。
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

    warn_html = ""
    if meta["warnings"]:
        lis = "".join(f"<li>{w}</li>" for w in meta["warnings"])
        warn_html = f'<div class="warn"><b>⚠ 历法校验</b><ul>{lis}</ul></div>'
    else:
        warn_html = '<div class="ok">✓ 双历法（tyme4py / lunar_python）四柱交叉校验一致</div>'

    return f"""
<style>
.lyy {{ font-family: "Songti SC","SimSun",serif; background:#1A0F0A; color:#E8D9B8; border-radius:12px; padding:18px 20px; max-width:860px; margin:auto; }}
.lyy .hd {{ text-align:center; border-bottom:1px solid #5a4426; padding-bottom:10px; margin-bottom:12px; }}
.lyy .hd .t1 {{ font-size:20px; color:#D4A847; letter-spacing:2px; }}
.lyy .hd .t2 {{ font-size:13px; color:#a08c62; margin-top:4px; }}
.lyy .grid {{ display:flex; gap:14px; flex-wrap:wrap; font-size:13px; margin-bottom:10px; }}
.lyy .grid .cell {{ background:#241610; border:1px solid #4a3520; border-radius:8px; padding:6px 12px; }}
.lyy .grid .cell b {{ color:#D4A847; font-weight:normal; }}
.lyy table {{ width:100%; border-collapse:collapse; }}
.lyy td {{ padding:5px 6px; border-bottom:1px dashed #3a2a18; vertical-align:middle; }}
.lyy .liushen {{ color:#b89b5e; width:52px; font-size:13px; }}
.lyy .yao-info {{ font-size:15px; }}
.lyy .yao-info .rel {{ color:#D4A847; }}
.lyy .yao-info .wx {{ color:#8f9c6a; font-size:13px; margin-left:2px; }}
.lyy .var {{ color:#c9b594; }}
.lyy .fushen {{ font-size:12px; color:#7d6a4a; }}
.lyy .bar {{ width:90px; }}
.yao-bar {{ display:inline-block; width:74px; height:10px; }}
.yao-yang {{ background:#D4A847; border-radius:2px; }}
.yao-yin {{ display:inline-flex; justify-content:space-between; }}
.yao-yin i {{ width:32px; height:10px; background:#D4A847; border-radius:2px; }}
.lyy .mark {{ width:80px; }}
.bdg {{ display:inline-block; font-size:11px; border-radius:4px; padding:0 5px; margin-right:3px; font-weight:normal; }}
.bdg.shi {{ background:#2e5c2e; color:#c6f0c6; }}
.bdg.ying {{ background:#5c2e2e; color:#f0c6c6; }}
.bdg.dong {{ background:#8B2500; color:#ffd9c6; }}
.bdg.kong {{ background:#3a3a3a; color:#bbb; }}
.bdg.po {{ background:#5c4a1a; color:#e8d9a0; }}
.lyy .arrow {{ color:#8B2500; width:20px; text-align:center; }}
.lyy .names {{ text-align:center; margin:12px 0 4px; font-size:17px; color:#E8D9B8; }}
.lyy .names b {{ color:#D4A847; }}
.lyy .warn {{ background:#3a1a10; border:1px solid #8B2500; border-radius:8px; padding:8px 12px; font-size:12px; color:#f0c0a0; margin-top:12px; }}
.lyy .warn ul {{ margin:4px 0 0; padding-left:18px; }}
.lyy .ok {{ background:#14240f; border:1px solid #2e5c2e; border-radius:8px; padding:6px 12px; font-size:12px; color:#a8d8a0; margin-top:12px; }}
.lyy .foot {{ text-align:center; font-size:11px; color:#6a5a40; margin-top:12px; }}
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
