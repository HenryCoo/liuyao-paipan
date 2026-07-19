# -*- coding: utf-8 -*-
"""
liuyao-unified Web 界面（Gradio）—— 明亮中国风 · 可换主题色。
"""
from __future__ import annotations

import datetime
import json
import os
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

_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
_HISTORY_FILE = os.path.join(_PROJECT_DIR, "history.json")

_METHOD_LABELS = {
    "铜钱摇卦（随机/可复现）": METHOD_COIN,
    "手动摇卦结果（0-3）": METHOD_MANUAL,
    "六爻数值（6/7/8/9）": METHOD_LINES,
    "卦码 + 动爻": METHOD_HEXCODE,
}

# ── 主题配色表 ──
# CSS 通过 var(--hue) 动态计算主色，这里存 hue 值。
THEME_HUES = {
    "朱砂红": 5,
    "秋香金": 40,
    "翡翠绿": 160,
    "藏青蓝": 220,
    "黛紫": 270,
}
DEFAULT_THEME = "朱砂红"


def theme_hue_html(name: str) -> str:
    """注入 <style> 块，修改 :root 的 --hue 变量以切换主题色。"""
    hue = THEME_HUES.get(name, 5)
    return f"<style>:root{{--hue:{hue};}}</style>"


# ── 历史记录管理 ──

def _load_history() -> list[dict]:
    if not os.path.exists(_HISTORY_FILE):
        return []
    with open(_HISTORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_history(entries: list[dict]):
    with open(_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def _add_history(entry: dict):
    entries = _load_history()
    entries.insert(0, entry)
    if len(entries) > 100:
        entries = entries[:100]
    _save_history(entries)


def _del_history(idx: int) -> list[dict]:
    entries = _load_history()
    if 0 <= idx < len(entries):
        entries.pop(idx)
        _save_history(entries)
    return entries


def _history_table(entries: list[dict]) -> list[list]:
    return [[e.get("time",""), e.get("question",""), e.get("gua",""), e.get("short",""), i]
            for i, e in enumerate(entries)]


# ── 日历辅助 ──

import calendar as _cal


def _days_in_month(year: int, month: int) -> int:
    return _cal.monthrange(year, month)[1]


def _build_day_choices(year: int, month: int) -> list[int]:
    return list(range(1, _days_in_month(year, month) + 1))


def _parse_ints(text: str, n: int = 6):
    parts = [p for p in (text or "").replace("，", ",").replace(" ", "").split(",") if p != ""]
    if len(parts) != n:
        raise gr.Error(f"需要 {n} 个数值，当前 {len(parts)} 个")
    try:
        return [int(p) for p in parts]
    except ValueError:
        raise gr.Error("输入包含非整数")


# ── 起卦 ──

def do_cast(method_label, year, month, day, hour, minute, seed, cnts_text, lines_text, bits, moving_text,
            calendar, late_zi_same_day):
    method = _METHOD_LABELS[method_label]
    when = datetime.datetime(int(year), int(month), int(day), int(hour), int(minute))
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
                raise gr.Error("动爻位置需为 1-6 的整数")
        else:
            kwargs["moving"] = []

    result = cast(method, **kwargs)
    html = render_html(result)
    state = result.to_json_dict()
    js = json.dumps(state, ensure_ascii=False, indent=2)
    return html, js, state


# ── AI 解卦（带缓冲区，避免逐字闪烁） ──

def do_interpret(result_state, api_key, base_url, model, question):
    if not result_state:
        yield "请先点击「起卦」获得排盘结果", "", ""
        return
    if not api_key:
        yield "请在左侧「AI 解卦设置」中填写 API Key", "", ""
        return

    reading = result_state.get("reading", result_state)
    buf = ""
    count = 0
    for chunk in interpret_stream(reading, api_key, base_url, model, question):
        buf += chunk
        count += 1
        if count % 8 == 0:
            yield buf, buf, (question or "")
    yield buf, buf, (question or "")


# ── 导出（含卦象信息头部） ──

def _build_header(result_state, question) -> str:
    if not result_state:
        return ""
    r = result_state.get("reading", result_state)
    lines = ["# 六爻排盘 · 解卦记录", "=" * 30, ""]
    lines.append(f"- **起卦时间**：{r.get('time','-')}")
    lines.append(f"- **干支四柱**：{r.get('bazi','-')}（旬空：{r.get('kongwang','-')}）")
    lines.append(f"- **月建**：{r.get('yuejian','-')}　**日辰**：{r.get('richen','-')}")
    lines.append(f"- **卦象**：{r.get('guagong','-')}宫 · {r.get('benguaming','-')} → {r.get('bianguaming','-')}")
    if r.get("bengua_type"):
        lines.append(f"- **卦型**：{' '.join(r['bengua_type'])}")
    lines.append(f"- **所问之事**：{question or '未指定'}")
    lines.append(f"- **导出时间**：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")
    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def save_md(text: str, result_state, question: str) -> str:
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(_PROJECT_DIR, f"liuyao_interpret_{ts}.md")
    header = _build_header(result_state, question)
    full = header + (text if text and text.strip() else "（无内容）")
    with open(path, "w", encoding="utf-8") as f:
        f.write(full)
    return path


def save_docx(text: str, result_state, question: str) -> str:
    from docx import Document
    from docx.shared import Pt

    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(_PROJECT_DIR, f"liuyao_interpret_{ts}.docx")
    doc = Document()
    doc.styles["Normal"].font.name = "SimSun"
    doc.styles["Normal"].font.size = Pt(11)

    doc.add_heading("六爻排盘 · 解卦记录", level=1)
    r = result_state.get("reading", result_state) if result_state else {}
    if r:
        doc.add_heading("起卦信息", level=2)
        doc.add_paragraph(f"起卦时间：{r.get('time','-')}")
        doc.add_paragraph(f"干支四柱：{r.get('bazi','-')}（旬空：{r.get('kongwang','-')}）")
        doc.add_paragraph(f"月建：{r.get('yuejian','-')}　日辰：{r.get('richen','-')}")
        doc.add_paragraph(f"卦象：{r.get('guagong','-')}宫 · {r.get('benguaming','-')} → {r.get('bianguaming','-')}")
        if r.get("bengua_type"):
            doc.add_paragraph(f"卦型：{' '.join(r['bengua_type'])}")
        doc.add_paragraph(f"所问之事：{question or '未指定'}")
        doc.add_paragraph(f"导出时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc.add_paragraph("")

    doc.add_heading("卦象解读", level=2)
    for para_text in (text or "").split("\n"):
        if para_text.strip():
            doc.add_paragraph(para_text)
        else:
            doc.add_paragraph("")
    doc.save(path)
    return path


def _save_and_return(text: str, result_state, question: str, fmt: str):
    if not text or not text.strip():
        raise gr.Error("没有可保存的内容，请先执行 AI 解卦")
    path = save_md(text, result_state, question) if fmt == "md" else save_docx(text, result_state, question)
    return f"[OK] Saved → {os.path.basename(path)} (in liuyao_unified/)"


# ═══════════════════════════════════════════
#  CSS —— 明亮中国风，全配色通过 CSS 变量驱动
# ═══════════════════════════════════════════

CSS = """
:root {
  --hue: 5;                           /* ← 主题色相：由主题下拉框注入 */

  /* 背景 */
  --bg-main: #FCF7F0;
  --bg-card: #FFFFFF;
  --bg-input: #FFFBF6;
  --bg-overlay: #FFF8F0;
  --bg-code: #FFF9F2;
  --bg-helper: #FFF8EC;

  /* 文字 */
  --text-primary: #3C2415;
  --text-secondary: #5C4033;
  --text-muted: #8B7355;
  --text-label: #5C4033;

  /* 边框 */
  --border-light: #E8DDD0;
  --border-medium: #D4C4B0;

  /* 主题色（从 --hue 计算） */
  --accent:       hsl(var(--hue), 65%, 42%);
  --accent-light: hsl(var(--hue), 65%, 88%);
  --accent-bg:    hsl(var(--hue), 40%, 95%);
  --accent-dark:  hsl(var(--hue), 65%, 28%);
  --accent-border:hsl(var(--hue), 40%, 80%);

  --radius: 10px;
}

.gradio-container {
  background: var(--bg-main) !important;
  font-family: "Songti SC","SimSun","Noto Serif SC","KaiTi",serif !important;
  max-width: 1480px !important; margin: 0 auto !important; padding: 16px 24px !important;
}

/* ── 标题 ── */
#title {
  text-align:center; padding:24px 0 10px;
  background: linear-gradient(180deg, var(--accent-bg), transparent);
  border-bottom: 2px solid var(--accent-border); margin-bottom: 24px;
  border-radius: 12px 12px 0 0;
}
#title h1 {
  font-size: 34px; letter-spacing: 12px; margin-bottom: 6px;
  color: var(--accent-dark); font-weight: 700;
  text-shadow: 0 1px 2px var(--accent-light);
}
#title p { color: var(--text-muted); font-size: 13px; letter-spacing: 2px; }

/* ── 卡片 / 表单 ── */
.gradio-container .form {
  background: var(--bg-card) !important;
  border: 1px solid var(--border-light) !important;
  border-radius: var(--radius) !important;
  padding: 14px !important;
  box-shadow: 0 2px 8px rgba(139,115,85,0.06) !important;
}

/* ── 输入框 ── */
.gradio-container input[type="text"],
.gradio-container input[type="password"],
.gradio-container input[type="number"],
.gradio-container textarea {
  background: var(--bg-input) !important;
  border: 1px solid var(--border-medium) !important;
  border-radius: 8px !important;
  color: var(--text-primary) !important;
  font-family: inherit !important;
  transition: border-color .2s, box-shadow .2s;
}
.gradio-container input:focus,
.gradio-container textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px var(--accent-light) !important;
  outline: none !important;
}

/* ── 标签 ── */
.gradio-container label,
.gradio-container .label-text {
  color: var(--text-label) !important;
  font-size: 13px !important; font-weight: 600 !important; letter-spacing: 1px;
}

/* ── Radio / Checkbox ── */
.gradio-container .gr-radio label,
.gradio-container .gr-checkbox label {
  color: var(--text-secondary) !important; font-size: 13px !important;
}

/* ── Dropdown ── */
.gradio-container .gr-dropdown {
  color: var(--text-primary) !important;
}

/* ── Placeholder ── */
.gradio-container input::placeholder,
.gradio-container textarea::placeholder {
  color: var(--text-muted) !important; opacity: 0.6;
}

/* ── 主按钮（起卦） ── */
button.primary {
  background: linear-gradient(135deg, var(--accent), var(--accent-dark)) !important;
  border: none !important; border-radius: var(--radius) !important;
  color: #FFFFFF !important; font-family: inherit !important;
  font-size: 17px !important; font-weight: 700 !important; letter-spacing: 6px;
  padding: 14px 28px !important; transition: all .3s !important;
  box-shadow: 0 3px 12px rgba(0,0,0,0.12) !important;
}
button.primary:hover {
  box-shadow: 0 5px 20px rgba(0,0,0,0.18) !important;
  transform: translateY(-1px);
}

/* ── 次要按钮 ── */
button.secondary {
  background: var(--accent-bg) !important;
  border: 1px solid var(--accent-border) !important;
  border-radius: var(--radius) !important;
  color: var(--accent-dark) !important;
  font-family: inherit !important;
  padding: 10px 20px !important; transition: all .3s !important;
  font-weight: 600 !important;
}
button.secondary:hover {
  background: var(--accent-light) !important;
  border-color: var(--accent) !important;
}

/* ── sm 按钮 ── */
button.sm { font-size: 13px !important; letter-spacing: 1px; }

/* ── 折叠面板 ── */
.gradio-container .accordion {
  border: 1px solid var(--border-light) !important;
  border-radius: var(--radius) !important;
  background: var(--bg-overlay) !important;
}
.gradio-container .accordion>.label-wrap {
  color: var(--accent-dark) !important; font-size: 13px !important; letter-spacing: 1px;
  font-weight: 600 !important;
}

/* ── 表格 ── */
.gradio-container .gr-dataframe table {
  background: var(--bg-card) !important;
}
.gradio-container .gr-dataframe th {
  color: var(--accent-dark) !important; font-weight: 700 !important;
  background: var(--accent-bg) !important;
  border-bottom: 2px solid var(--accent-border) !important;
}
.gradio-container .gr-dataframe td {
  color: var(--text-primary) !important;
  border-bottom: 1px solid var(--border-light) !important;
}

/* ── Code 区域 ── */
.gradio-container .gr-code {
  background: var(--bg-code) !important;
  border: 1px solid var(--border-light) !important;
  border-radius: 8px !important;
  color: var(--text-primary) !important;
}

/* ── 滚动条 ── */
.gradio-container ::-webkit-scrollbar { width: 6px; }
.gradio-container ::-webkit-scrollbar-track {
  background: var(--bg-overlay); border-radius: 3px;
}
.gradio-container ::-webkit-scrollbar-thumb {
  background: var(--accent-border); border-radius: 3px;
}
.gradio-container ::-webkit-scrollbar-thumb:hover {
  background: var(--accent);
}

/* ── 分隔线 ── */
.gradio-container hr, .gradio-container .divider {
  border-color: var(--border-light) !important;
}

/* ── 隐藏页脚 ── */
.gradio-container .footer { display: none !important; }

/* ── 保存成功提示 ── */
.gradio-container .gr-textbox[data-testid="textbox"] input[readonly],
.gradio-container .gr-textbox textarea[readonly] {
  color: #2E7D32 !important; font-weight: 600 !important;
}
"""


# ══════════════════════════════
#  界面构建
# ══════════════════════════════

def build_app():
    with gr.Blocks(title="六爻排盘 · liuyao-unified") as demo:

        # ── 主题选择器 ──
        with gr.Row():
            with gr.Column(scale=8):
                gr.HTML(f"""
                <div id="title">
                  <h1>六 爻 排 盘</h1>
                  <p>liuyao-unified · divicast · 双历法校验 · AI 智能解卦 · 仅供学习交流</p>
                </div>""")
            with gr.Column(scale=1, min_width=140):
                theme_dd = gr.Dropdown(
                    choices=list(THEME_HUES.keys()),
                    value=DEFAULT_THEME,
                    label="主题色",
                    interactive=True,
                )
        theme_inject = gr.HTML(theme_hue_html(DEFAULT_THEME))

        with gr.Row():
            # ── 左：输入 ──
            with gr.Column(scale=4):
                method = gr.Radio(choices=list(_METHOD_LABELS.keys()),
                    value="铜钱摇卦（随机/可复现）", label="起卦方式")
                with gr.Row():
                    now = datetime.datetime.now()
                    year_dd = gr.Dropdown(
                        choices=list(range(now.year - 5, now.year + 6)),
                        value=now.year, label="年", scale=2,
                    )
                    month_dd = gr.Dropdown(
                        choices=list(range(1, 13)),
                        value=now.month, label="月", scale=1,
                    )
                    day_dd = gr.Dropdown(
                        choices=list(range(1, _days_in_month(now.year, now.month) + 1)),
                        value=now.day, label="日", scale=1,
                    )
                    hour_dd = gr.Dropdown(
                        choices=list(range(0, 24)),
                        value=now.hour, label="时", scale=1,
                    )
                    minute_dd = gr.Dropdown(
                        choices=list(range(0, 60)),
                        value=now.minute, label="分", scale=1,
                    )
                    seed = gr.Number(label="种子（可复现，空=真随机）", value=None, precision=0, scale=1)

                cnts_text = gr.Textbox(
                    label="三铜钱：每爻字面朝上数 0-3（字=阴，背=阳）初→上爻，逗号分隔",
                    placeholder="2,1,3,2,1,2", visible=False)
                lines_text = gr.Textbox(
                    label="六爻数值：6老阴动/7少阳/8少阴/9老阳动。初→上爻，逗号分隔",
                    placeholder="8,7,9,8,7,8", visible=False)
                cnts_helper = gr.HTML("""
                <div style="background:#FFF8EC;border:1px solid #D4C4B0;border-radius:8px;padding:10px 14px;margin:4px 0;font-size:12px;color:#5C4033;">
                  <b style="color:#B8402A;">对照表</b><br>
                  <table style="width:100%;border-collapse:collapse;margin:4px 0;">
                    <tr><th style="text-align:left;padding:2px 6px;border-bottom:2px solid #D4C4B0;color:#B8402A;">字面数</th>
                        <th style="text-align:left;padding:2px 6px;border-bottom:2px solid #D4C4B0;color:#B8402A;">背面</th>
                        <th style="text-align:left;padding:2px 6px;border-bottom:2px solid #D4C4B0;color:#B8402A;">雅称</th>
                        <th style="text-align:left;padding:2px 6px;border-bottom:2px solid #D4C4B0;color:#B8402A;">数值</th></tr>
                    <tr><td style="padding:2px 6px;">0</td><td style="padding:2px 6px;">3背</td><td style="padding:2px 6px;color:#B8402A;font-weight:600;">老阴动</td><td style="padding:2px 6px;">6</td></tr>
                    <tr><td style="padding:2px 6px;">1</td><td style="padding:2px 6px;">2背</td><td style="padding:2px 6px;">少阳</td><td style="padding:2px 6px;">7</td></tr>
                    <tr><td style="padding:2px 6px;">2</td><td style="padding:2px 6px;">1背</td><td style="padding:2px 6px;">少阴</td><td style="padding:2px 6px;">8</td></tr>
                    <tr><td style="padding:2px 6px;">3</td><td style="padding:2px 6px;">0背</td><td style="padding:2px 6px;color:#B8402A;font-weight:600;">老阳动</td><td style="padding:2px 6px;">9</td></tr>
                  </table>
                  <span style="color:#8B7355;">字面 = 有字一面（阴）· 背面 = 无字一面（阳）</span>
                </div>""", visible=False)
                with gr.Row(visible=False) as hexcode_row:
                    bits = gr.Textbox(label="卦码（6位0/1，初爻在前）", placeholder="011010", scale=1)
                    moving_text = gr.Textbox(label="动爻位置（1-6，可空）", placeholder="4,5,6", scale=1)
                with gr.Row():
                    calendar = gr.Radio(choices=["tyme4py", "lunar_python"], value="tyme4py",
                        label="主历法")
                    late_zi_same_day = gr.Checkbox(value=False, label="晚子时按当日")
                btn = gr.Button("起 卦", variant="primary", size="lg")

                gr.HTML('<hr style="border:0;border-top:1px solid #E8DDD0;margin:20px 0 12px;">')
                question = gr.Textbox(label="您想问的问题（选填）", placeholder="感情？事业？财运？", scale=1)
                with gr.Accordion("AI 解卦设置", open=False):
                    api_key = gr.Textbox(label="API Key", placeholder="sk-...", type="password")
                    base_url = gr.Textbox(label="API 地址", value="https://api.deepseek.com/v1")
                    model = gr.Textbox(label="模型", value="deepseek-chat")
                ai_btn = gr.Button("AI 解卦", variant="secondary")

            # ── 右：输出 ──
            with gr.Column(scale=8):
                out_html = gr.HTML(label="排盘结果")

                interpret_state = gr.State("")
                interpret_out = gr.Textbox(
                    label="卦象解读（流式输出）",
                    lines=28, max_lines=40,
                    value="点击「AI 解卦」后结果将显示在此处",
                    interactive=False,
                )
                with gr.Row():
                    md_btn = gr.Button("Save .md", size="sm", min_width=100)
                    docx_btn = gr.Button("Save .docx", size="sm", min_width=100)
                    save_msg = gr.Textbox(label="", visible=True, show_label=False, scale=4, max_lines=2)

                gr.HTML('<hr style="border:0;border-top:1px solid #E8DDD0;margin:20px 0 10px;">')
                with gr.Accordion("历史记录", open=False):
                    history_df = gr.Dataframe(
                        headers=["时间", "问题", "卦象", "摘要", "#"],
                        datatype=["str","str","str","str","number"],
                        value=[["","","","",""]],
                        row_count=8, column_count=(5,"fixed"),
                        label="最近 100 条记录",
                    )
                    with gr.Row():
                        del_idx = gr.Number(value=0, label="删除第 # 行", scale=1, minimum=0, precision=0)
                        del_btn = gr.Button("删除此行", size="sm", scale=0)
                        refresh_btn = gr.Button("刷新", size="sm", scale=0)
                    with gr.Accordion("标准 JSON", open=False):
                        out_json = gr.Code(language="json", label="")

        # ── 状态 ──
        result_state = gr.State(None)
        current_question = gr.State("")

        # ── 主题切换 ──
        theme_dd.change(theme_hue_html, theme_dd, theme_inject)

        # ── 起卦方式切换 ──
        def toggle(m):
            show_manual = _METHOD_LABELS[m] == METHOD_MANUAL
            show_lines = _METHOD_LABELS[m] == METHOD_LINES
            show_hex = _METHOD_LABELS[m] == METHOD_HEXCODE
            show_coin = _METHOD_LABELS[m] == METHOD_COIN
            return (
                gr.update(visible=show_manual), gr.update(visible=show_lines),
                gr.update(visible=show_hex), gr.update(visible=show_coin),
                gr.update(visible=show_manual),
            )
        method.change(toggle, method, [cnts_text, lines_text, hexcode_row, seed, cnts_helper])

        # ── 起卦 ──
        btn.click(do_cast,
            [method, year_dd, month_dd, day_dd, hour_dd, minute_dd, seed, cnts_text, lines_text, bits, moving_text, calendar, late_zi_same_day],
            [out_html, out_json, result_state])

        # ── 年月变 → 日自动更新 ──
        def update_day(y, m, cur_day):
            max_d = _days_in_month(int(y), int(m))
            choices = list(range(1, max_d + 1))
            val = int(cur_day) if int(cur_day) <= max_d else max_d
            return gr.update(choices=choices, value=val)
        for src in (year_dd, month_dd):
            src.change(update_day, [year_dd, month_dd, day_dd], day_dd)

        # ── AI 解卦 ──
        ai_btn.click(do_interpret,
            [result_state, api_key, base_url, model, question],
            [interpret_out, interpret_state, current_question])

        # ── 保存 ──
        md_btn.click(lambda s, rs, q: _save_and_return(s, rs, q, "md"),
            [interpret_state, result_state, current_question], save_msg)
        docx_btn.click(lambda s, rs, q: _save_and_return(s, rs, q, "docx"),
            [interpret_state, result_state, current_question], save_msg)

        # ── 历史自动保存 ──
        def auto_save_history(result_state, question, text):
            if not text or not text.strip():
                return gr.update(), ""
            gua = ""
            if result_state and "reading" in result_state:
                r = result_state["reading"]
                gua = f"{r.get('guagong','')}宫·{r.get('benguaming','')}→{r.get('bianguaming','')}"
            short = text.strip().split("\n")[0][:60] if text.strip() else ""
            _add_history({
                "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "question": question or "无",
                "gua": gua,
                "short": short,
            })
            entries = _load_history()
            return gr.update(value=_history_table(entries)), ""

        ai_btn.click(auto_save_history, [result_state, question, interpret_state], [history_df, save_msg])

        # ── 历史操作 ──
        def do_del(idx):
            entries = _del_history(int(idx))
            return gr.update(value=_history_table(entries))
        del_btn.click(do_del, del_idx, history_df)

        def do_refresh():
            entries = _load_history()
            return gr.update(value=_history_table(entries))
        refresh_btn.click(do_refresh, None, history_df)

    return demo


if __name__ == "__main__":
    build_app().launch(css=CSS, server_name="127.0.0.1", server_port=7860, inbrowser=True)
