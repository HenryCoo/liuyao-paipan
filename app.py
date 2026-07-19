# -*- coding: utf-8 -*-
"""
liuyao-unified Web 界面（Gradio）。

整合三家之长的一体化六爻排盘 + AI 解卦：
- divicast        → 排盘内核 + 标准 JSON
- liuyao-engine   → 双历法交叉校验 + seed 可复现
- amanotaiga/liuyao → 可视化 Web 排盘 + 多种起卦方式
- AI 解卦          → 对接 LLM API 进行专业卦象解读（排盘结果正下方）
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
    interpret_stream,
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
    state = result.to_json_dict()
    js = json.dumps(state, ensure_ascii=False, indent=2)
    return html, js, state


def do_interpret(result_state, api_key, base_url, model, question):
    """流式 AI 解卦。"""
    if not result_state:
        yield "⚠ **请先点击「起卦」获得排盘结果**"
        return
    if not api_key:
        yield "⚠ **请在左侧「AI 解卦设置」中填写 API Key**"
        return
    # BUG 修复：state 是 {meta, calendar_check, reading}，解卦需要 reading 部分
    reading = result_state.get("reading", result_state)
    yield from interpret_stream(reading, api_key, base_url, model, question)


CSS = """
/* ── 全局背景与字体 ── */
.gradio-container {
    background: linear-gradient(145deg, #0f0a06 0%, #1a0f0a 50%, #120b07 100%) !important;
    font-family: "Songti SC", "SimSun", "Noto Serif SC", serif !important;
    max-width: 1400px !important;
    margin: 0 auto !important;
    padding: 16px 24px !important;
}

/* ── 标题区 ── */
#title {
    text-align: center;
    padding: 20px 0 8px;
    background: linear-gradient(180deg, rgba(212,168,71,0.08), transparent);
    border-bottom: 1px solid rgba(212,168,71,0.15);
    margin-bottom: 20px;
    border-radius: 12px 12px 0 0;
}
#title h1 {
    font-size: 32px;
    letter-spacing: 10px;
    margin-bottom: 6px;
    color: #D4A847;
    text-shadow: 0 2px 8px rgba(212,168,71,0.2);
    font-weight: 600;
}
#title p {
    color: #8a7a5c;
    font-size: 13px;
    letter-spacing: 2px;
    opacity: 0.8;
}

/* ── 输入面板 ── */
.gradio-container .form {
    background: rgba(30,20,14,0.6) !important;
    border: 1px solid rgba(74,53,32,0.5) !important;
    border-radius: 12px !important;
    padding: 14px !important;
    backdrop-filter: blur(4px);
}

/* ── Radio ── */
.gr-radio label, .gr-checkbox label {
    color: #c9b594 !important;
    font-size: 13px !important;
}

/* ── Textbox / Number ── */
.gradio-container input[type="text"],
.gradio-container input[type="password"],
.gradio-container input[type="number"],
.gradio-container textarea {
    background: rgba(15,10,7,0.8) !important;
    border: 1px solid rgba(74,53,32,0.6) !important;
    border-radius: 8px !important;
    color: #e8d9b8 !important;
    font-family: inherit !important;
    transition: border-color 0.2s, box-shadow 0.2s;
}
.gradio-container input:focus,
.gradio-container textarea:focus {
    border-color: #D4A847 !important;
    box-shadow: 0 0 0 2px rgba(212,168,71,0.1) !important;
    outline: none !important;
}

/* ── Label ── */
.gradio-container label {
    color: #a08c62 !important;
    font-size: 12px !important;
    font-weight: 500 !important;
    letter-spacing: 1px;
}

/* ── 按钮 ── */
button.primary {
    background: linear-gradient(135deg, #8B2500, #6B1C00) !important;
    border: none !important;
    border-radius: 10px !important;
    color: #f0d9b0 !important;
    font-family: inherit !important;
    font-size: 16px !important;
    font-weight: 600 !important;
    letter-spacing: 4px;
    padding: 12px 24px !important;
    transition: all 0.3s !important;
    box-shadow: 0 2px 8px rgba(139,37,0,0.3) !important;
}
button.primary:hover {
    background: linear-gradient(135deg, #a03000, #8B2500) !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 16px rgba(139,37,0,0.5) !important;
}
button.secondary {
    background: rgba(212,168,71,0.15) !important;
    border: 1px solid rgba(212,168,71,0.3) !important;
    border-radius: 10px !important;
    color: #D4A847 !important;
    font-family: inherit !important;
    font-size: 14px !important;
    padding: 10px 20px !important;
    transition: all 0.3s !important;
}
button.secondary:hover {
    background: rgba(212,168,71,0.25) !important;
    border-color: rgba(212,168,71,0.5) !important;
}

/* ── Accordion ── */
.gradio-container .accordion {
    border: 1px solid rgba(74,53,32,0.4) !important;
    border-radius: 10px !important;
    background: rgba(30,20,14,0.4) !important;
}
.gradio-container .accordion > .label-wrap {
    color: #D4A847 !important;
    font-size: 13px !important;
    letter-spacing: 1px;
}

/* ── Markdown 输出 ── */
.gradio-container .markdown-body,
.gradio-container .prose {
    color: #d9c9a0 !important;
    font-family: inherit !important;
    font-size: 14px !important;
    line-height: 1.8 !important;
}
.gradio-container .markdown-body h1,
.gradio-container .markdown-body h2,
.gradio-container .markdown-body h3,
.gradio-container .markdown-body h4 {
    color: #D4A847 !important;
    border-color: rgba(212,168,71,0.2) !important;
    font-family: inherit !important;
}
.gradio-container .markdown-body strong {
    color: #e8d9b8 !important;
}
.gradio-container .markdown-body blockquote {
    border-left-color: #8B2500 !important;
    background: rgba(139,37,0,0.08) !important;
    color: #c9b594 !important;
}
.gradio-container .markdown-body code {
    background: rgba(212,168,71,0.12) !important;
    color: #D4A847 !important;
    border-radius: 4px !important;
    padding: 1px 6px !important;
}
.gradio-container .markdown-body pre {
    background: rgba(15,10,7,0.9) !important;
    border: 1px solid rgba(74,53,32,0.5) !important;
    border-radius: 8px !important;
}

/* ── HTML 组件 ── */
.gradio-container .html-container {
    border-radius: 12px !important;
}

/* ── Code 组件 ── */
.gradio-container .code-wrap {
    border-radius: 8px !important;
}

/* ── 分隔线 ── */
.gradio-container hr {
    border-color: rgba(74,53,32,0.4) !important;
}

/* ── 滚动条 ── */
.gradio-container ::-webkit-scrollbar {
    width: 6px;
}
.gradio-container ::-webkit-scrollbar-track {
    background: rgba(15,10,7,0.5);
    border-radius: 3px;
}
.gradio-container ::-webkit-scrollbar-thumb {
    background: rgba(212,168,71,0.3);
    border-radius: 3px;
}
.gradio-container ::-webkit-scrollbar-thumb:hover {
    background: rgba(212,168,71,0.5);
}

/* ── 页面底部留白 ── */
.gradio-container .footer {
    display: none !important;
}
"""


def build_app():
    with gr.Blocks(title="六爻排盘 · liuyao-unified") as demo:
        gr.HTML("""
        <div id="title">
          <h1>六 爻 排 盘</h1>
          <p>liuyao-unified · 内核 divicast · 双历法交叉校验 · AI 智能解卦 · 仅供学习交流</p>
        </div>""")

        with gr.Row():
            # ── 左：输入 ──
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
                    label="三铜钱结果：每爻字面向上的个数（0-3）。字面(有字)=阴，背面(无字)=阳。"
                          "初爻→上爻，逗号分隔",
                    placeholder="2,1,3,2,1,2", visible=False,
                )
                lines_text = gr.Textbox(
                    label="六爻数值：6老阴(▬▬动) / 7少阳(━━━) / 8少阴(▬▬) / 9老阳(━━━动)。"
                          "初爻→上爻，逗号分隔",
                    placeholder="8,7,9,8,7,8", visible=False,
                )
                cnts_helper = gr.HTML("""
                <div style="background:#241610;border:1px solid #4a3520;border-radius:8px;padding:8px 12px;margin:4px 0;font-size:12px;color:#c9b594;">
                  <b style="color:#D4A847;">字面数 ↔ 六爻数值 对照表</b><br>
                  <table style="width:100%;border-collapse:collapse;margin:4px 0;">
                    <tr><th style="text-align:left;border-bottom:1px solid #3a2a18;padding:2px 6px;">字面数</th>
                        <th style="text-align:left;border-bottom:1px solid #3a2a18;padding:2px 6px;">背面数</th>
                        <th style="text-align:left;border-bottom:1px solid #3a2a18;padding:2px 6px;">雅称</th>
                        <th style="text-align:left;border-bottom:1px solid #3a2a18;padding:2px 6px;">数值</th>
                        <th style="text-align:left;border-bottom:1px solid #3a2a18;padding:2px 6px;">爻象</th></tr>
                    <tr><td style="padding:2px 6px;">0</td><td style="padding:2px 6px;">3背</td><td style="padding:2px 6px;">老阴（动）</td><td style="padding:2px 6px;">6</td><td style="padding:2px 6px;">▬▬ × → ━━━</td></tr>
                    <tr><td style="padding:2px 6px;">1</td><td style="padding:2px 6px;">2背</td><td style="padding:2px 6px;">少阳</td><td style="padding:2px 6px;">7</td><td style="padding:2px 6px;">━━━</td></tr>
                    <tr><td style="padding:2px 6px;">2</td><td style="padding:2px 6px;">1背</td><td style="padding:2px 6px;">少阴</td><td style="padding:2px 6px;">8</td><td style="padding:2px 6px;">▬▬</td></tr>
                    <tr><td style="padding:2px 6px;">3</td><td style="padding:2px 6px;">0背</td><td style="padding:2px 6px;">老阳（动）</td><td style="padding:2px 6px;">9</td><td style="padding:2px 6px;">━━━ ○ → ▬▬</td></tr>
                  </table>
                  <span style="color:#8f9c6a;">💡 <b>字面</b> = 有字的一面（阴） | <b>背面</b> = 无字的一面（阳）<br>
                  摇铜钱 6 次，每次数几个<b>字面朝上</b>，按顺序填入即可。</span>
                </div>""", visible=False)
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

                # ── AI 解卦区域 ──
                gr.HTML('<div style="border-top:1px solid rgba(212,168,71,0.15);margin:20px 0 16px;"></div>')
                question = gr.Textbox(
                    label="您想问的问题（选填）",
                    placeholder="例如：近期感情运势如何？", scale=1
                )
                with gr.Accordion("🤖 AI 解卦设置", open=False):
                    api_key = gr.Textbox(
                        label="API Key",
                        placeholder="sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
                        type="password",
                    )
                    base_url = gr.Textbox(
                        label="API 地址", value="https://api.deepseek.com/v1",
                        placeholder="https://api.deepseek.com/v1",
                    )
                    model = gr.Textbox(
                        label="模型名", value="deepseek-chat",
                        placeholder="deepseek-chat / gpt-4o / etc.",
                    )
                ai_btn = gr.Button("🤖 AI 解卦", variant="secondary")

            # ── 右：输出 ──
            with gr.Column(scale=8):
                out_html = gr.HTML(label="排盘结果")
                interpret_out = gr.Markdown(
                    label="卦象解读",
                    value="*点击「AI 解卦」按钮后，解卦结果将显示在此处*",
                )
                with gr.Accordion("标准 JSON（LLM 友好）", open=False):
                    out_json = gr.Code(language="json", label="")

        # ── 状态 ──
        result_state = gr.State(None)

        # ── 事件绑定 ──

        # 起卦方式切换
        def toggle(m):
            show_manual = _METHOD_LABELS[m] == METHOD_MANUAL
            show_lines = _METHOD_LABELS[m] == METHOD_LINES
            show_hex = _METHOD_LABELS[m] == METHOD_HEXCODE
            show_coin = _METHOD_LABELS[m] == METHOD_COIN
            return (
                gr.update(visible=show_manual),
                gr.update(visible=show_lines),
                gr.update(visible=show_hex),
                gr.update(visible=show_coin),
                gr.update(visible=show_manual),
            )
        method.change(toggle, method, [cnts_text, lines_text, hexcode_row, seed, cnts_helper])

        # 起卦
        btn.click(
            do_cast,
            [method, time_text, seed, cnts_text, lines_text, bits, moving_text, calendar, late_zi_same_day],
            [out_html, out_json, result_state],
        )

        # AI 解卦
        ai_btn.click(
            do_interpret,
            [result_state, api_key, base_url, model, question],
            [interpret_out],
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
