# -*- coding: utf-8 -*-
"""
liuyao-unified Web 界面（Gradio）。

整合三家之长的一体化六爻排盘：
- divicast        → 排盘内核 + 标准 JSON
- liuyao-engine   → 双历法交叉校验 + seed 可复现
- amanotaiga/liuyao → 可视化 Web 排盘 + 多种起卦方式
"""
from __future__ import annotations

import datetime
import json
import sys

import gradio as gr

sys.stdout.reconfigure(encoding="utf-8")

from liuyao_core import (
    METHOD_COIN,
    METHOD_HEXCODE,
    METHOD_LINES,
    METHOD_MANUAL,
    cast,
    render_html,
)

_METHOD_LABELS = {
    "铜钱摇卦（随机/可复现）": METHOD_COIN,
    "手动摇卦结果（0-3）": METHOD_MANUAL,
    "六爻数值（6/7/8/9）": METHOD_LINES,
    "卦码 + 动爻": METHOD_HEXCODE,
}


def _parse_dt(text: str):
    text = (text or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise gr.Error("时间格式应为 YYYY-MM-DD HH:MM（留空则用当前时间）")


def _parse_ints(text: str, n: int = 6):
    parts = [p for p in (text or "").replace("，", ",").replace(" ", "").split(",") if p != ""]
    if len(parts) != n:
        raise gr.Error(f"需要 {n} 个数值（用逗号分隔），当前 {len(parts)} 个")
    try:
        return [int(p) for p in parts]
    except ValueError:
        raise gr.Error("输入包含非整数，请检查")


def do_cast(method_label, time_text, seed, cnts_text, lines_text, bits, moving_text,
            calendar, late_zi_same_day):
    method = _METHOD_LABELS[method_label]
    when = _parse_dt(time_text)
    kwargs = {"when": when, "calendar": calendar, "late_zi_same_day": late_zi_same_day}

    if method == METHOD_COIN:
        kwargs["seed"] = int(seed) if seed is not None else None
    elif method == METHOD_MANUAL:
        kwargs["cnts"] = _parse_ints(cnts_text)
    elif method == METHOD_LINES:
        kwargs["lines"] = _parse_ints(lines_text)
    elif method == METHOD_HEXCODE:
        kwargs["bits"] = (bits or "").strip()
        if moving_text and moving_text.strip():
            raw = [p for p in moving_text.replace("，", ",").replace(" ", "").split(",") if p]
            try:
                kwargs["moving"] = [int(x) for x in raw]
            except ValueError:
                raise gr.Error("动爻位置需为 1-6 的整数（逗号分隔）")
        else:
            kwargs["moving"] = []

    result = cast(method, **kwargs)
    html = render_html(result)
    js = json.dumps(result.to_json_dict(), ensure_ascii=False, indent=2)
    return html, js


CSS = """
.gradio-container {background: #120B07 !important;}
#title {text-align:center; color:#D4A847; font-family:"Songti SC","SimSun",serif;}
#title h1 {font-size:28px; letter-spacing:6px; margin-bottom:4px;}
#title p {color:#a08c62; font-size:13px;}
"""


def build_app():
    with gr.Blocks(title="六爻排盘 · liuyao-unified") as demo:
        gr.HTML("""
        <div id="title">
          <h1>六 爻 排 盘</h1>
          <p>liuyao-unified · 内核 divicast · 双历法交叉校验 · 标准 JSON 输出 · 仅供学习交流</p>
        </div>""")

        with gr.Row():
            with gr.Column(scale=4):
                method = gr.Radio(
                    choices=list(_METHOD_LABELS.keys()),
                    value="铜钱摇卦（随机/可复现）",
                    label="起卦方式",
                )
                with gr.Row():
                    time_text = gr.Textbox(
                        label="起卦时间（留空=当前时间）",
                        placeholder="2026-07-19 15:00",
                        scale=2,
                    )
                    seed = gr.Number(label="随机种子（可复现，留空=真随机）", value=None, precision=0, scale=1)

                cnts_text = gr.Textbox(
                    label="摇卦结果：每爻字面朝上数 0-3（初爻→上爻，逗号分隔）",
                    placeholder="2,1,3,2,1,2", visible=False,
                )
                lines_text = gr.Textbox(
                    label="六爻数值：6老阴/7少阳/8少阴/9老阳（初爻→上爻，逗号分隔）",
                    placeholder="8,7,9,8,7,8", visible=False,
                )
                with gr.Row(visible=False) as hexcode_row:
                    bits = gr.Textbox(label="卦码（6位 0/1，初爻在前，1=阳）", placeholder="011010", scale=1)
                    moving_text = gr.Textbox(label="动爻位置（1-6，逗号分隔，可空）", placeholder="4,5,6", scale=1)

                with gr.Row():
                    calendar = gr.Radio(
                        choices=["tyme4py", "lunar_python"], value="tyme4py",
                        label="主历法（不一致时以它为准）",
                    )
                    late_zi_same_day = gr.Checkbox(
                        value=False, label="晚子时日柱按当日（子正换日流派）",
                    )

                btn = gr.Button("起 卦", variant="primary", size="lg")

            with gr.Column(scale=8):
                out_html = gr.HTML(label="排盘")
                with gr.Accordion("标准 JSON（LLM 友好）", open=False):
                    out_json = gr.Code(language="json", label="")

        def toggle(m):
            return (
                gr.update(visible=_METHOD_LABELS[m] == METHOD_MANUAL),
                gr.update(visible=_METHOD_LABELS[m] == METHOD_LINES),
                gr.update(visible=_METHOD_LABELS[m] == METHOD_HEXCODE),
                gr.update(visible=_METHOD_LABELS[m] == METHOD_COIN),
            )

        method.change(toggle, method, [cnts_text, lines_text, hexcode_row, seed])

        btn.click(
            do_cast,
            [method, time_text, seed, cnts_text, lines_text, bits, moving_text, calendar, late_zi_same_day],
            [out_html, out_json],
        )

        gr.Examples(
            examples=[
                ["手动摇卦结果（0-3）", "2026-07-19 15:00", None, "2,1,3,2,1,2", "", "", "", "tyme4py", False],
                ["铜钱摇卦（随机/可复现）", "2026-07-19 15:00", 42, "", "", "", "", "tyme4py", False],
                ["卦码 + 动爻", "2026-06-29 14:30", None, "", "", "011010", "4,5,6", "tyme4py", False],
            ],
            inputs=[method, time_text, seed, cnts_text, lines_text, bits, moving_text, calendar, late_zi_same_day],
            outputs=[out_html, out_json],
            fn=do_cast,
            cache_examples=False,
        )
    return demo


if __name__ == "__main__":
    build_app().launch(css=CSS, server_name="127.0.0.1", server_port=7860, inbrowser=True)
