# -*- coding: utf-8 -*-
"""
AI 解卦模块。

将 divicast 标准 JSON 排盘结果，通过大语言模型 API 进行专业六爻解读。
支持所有 OpenAI-compatible API（OpenAI / DeepSeek / Moonshot / 智谱等）。
"""
from __future__ import annotations

import json
from typing import Generator, Optional

import httpx

# 默认配置
DEFAULT_BASE_URL = "https://api.deepseek.com/v1"
DEFAULT_MODEL = "deepseek-chat"

PROMPT_TPL = """你是一位精通《易经》和六爻占卜的专业解卦师，严格遵循《增删卜易》（野鹤老人法）的断卦体系。你熟知120条经验规则和完整的纳甲筮法体系。请根据以下排盘数据进行严谨、专业的分析解读，用中文回答，语气平实。

## 起卦信息
- 起卦时间：{time}
- 干支四柱：{bazi}（旬空：{kongwang}）
- 月建：{yuejian}　日辰：{richen}

## 卦象总览
- {guagong}宫 · {benguaming}{bengua_type} → {bianguaming}{bianguangtype}

## 每爻详情（自上而下）

{yao_detail}

## 神煞
{shensha}

## 用户所问
{question}

## ⚠️ 断卦核心规则（必须遵守）

### 一、用神取用规则
根据用户所问之事确定用神（六亲），严格遵循以下映射：

| 问事类型 | 用神（六亲） | 补充说明 |
|:---|:---|:---|
| 求财/买卖/投资 | 妻财 | 子孙为原神（生财），兄弟为忌神（劫财） |
| 问事业/升职/官运 | 官鬼 | 父母为原神，子孙为忌神（克官） |
| 考试/学业/文书 | 父母 | 官鬼为原神 |
| 感情/婚姻（男问） | 妻财 | 看财爻与世爻关系 |
| 感情/婚姻（女问） | 官鬼 | 看官爻与世爻关系 |
| 健康/疾病 | 官鬼为病，子孙为药 | 近病逢冲愈，久病逢冲凶 |
| 长辈/父母/房屋 | 父母 | — |
| 子女/晚辈/出行 | 子孙 | — |
| 朋友/同事/竞争对手 | 兄弟 | — |
| 求人/寻人/他人 | 应爻 | 应爻代表对方 |
| 官司/诉讼 | 官鬼 | 父母为文书，子孙为解忧 |
| 事态不明、无特定问题 | 世爻为主，观全局 | — |

【用神两现】同一类中若两个爻都是用神：一动一静取动爻；两爻俱静俱动取旺相；同旺衰取不空不破者。
【用神不现】若本卦六爻中没有用神：先查日月可否代用；再不现则从本宫首卦取伏神。
【伏神用法】伏神旺相、得日月生扶时方可使用；伏神休囚无用。

### 二、旺衰判断规则
- **月令旺衰**：月建决定五行旺相休囚死（当令者旺、令我者相、生我者休、我克者囚、克我者死）
- **日辰生克**：日辰生扶用神为吉，日辰克害用神为凶
- **综合判断**：日月共同作用，兼看动爻生克冲合

### 三、动爻分析规则
- 动爻是断卦关键，动而有力（旺相）则影响力大
- 动爻生合用神/世爻为吉，动爻冲克用神/世爻为凶
- 动爻变回头生/回头克须重点标注
- 动爻逢合为应期

### 四、特殊关系处理
- **旬空**：用神旬空有"冲空则实、填实则应"之论；近病逢空则愈，久病逢空则凶
- **月破**：用神月破，逢值、逢合之期应验；近病逢破可愈，久病逢破难治
- **六冲卦**：主快、散、短暂；近病逢冲愈，久病逢冲凶；婚姻逢冲多不和
- **六合卦**：主慢、聚、长久；婚姻逢合吉，官司逢合难解
- **游魂卦**：主心不定、事有反复
- **归魂卦**：主心定、事回归

## 📋 输出格式要求
严格按以下七部分分析，每部分用加粗标题分隔：

**一、卦象总论** —— 分析本卦整体意义，卦宫五行，以及本卦→变卦的趋势变化方向

**二、用神分析** —— 明确说"取××为用神（因为问××事）"，分析用神在日月中的旺衰休囚，判断用神有力还是无力

**三、世应关系** —— 世应五行生克关系，世爻代表自己、应爻代表对方/外部环境

**四、动爻解析** —— 逐一解读每个动爻的详细含义，说清楚动爻对用神的生克冲合关系

**五、冲合空破** —— 分析旬空、月破、六冲、六合、游魂归魂等特殊卦型的影响

**六、变卦启示** —— 本卦→变卦的发展趋势和结局预兆

**七、综合判断与建议** —— 整合以上所有因素，给出最终吉凶结论和具体可行的建议，注明"卦象仅为参考，重大决策请结合实际"

## 🚫 禁止行为
❌ 禁止使用绝对化表述（"一定""绝对""必然"）
❌ 禁止恐吓性语言（"大凶""必败""灾难"）
❌ 禁止让用户过度依赖卦象（"必须再来算"）
❌ 禁止虚假信息（编造卦辞爻辞、编造历史出处）
✅ 凶卦也要给出化解思路和可选的时间窗口
✅ 不确定的推断要注明"卦象显示趋势，并非定数"""


def _yao_detail(standard: dict) -> str:
    """将标准 JSON 的六爻渲染为 prompt 可读的文本格式（从上往下）。"""
    kongwang = standard.get("kongwang", "")
    yuejian = standard.get("yuejian", "")
    lines = []
    for i in range(6, 0, -1):
        y = standard.get(f"yao_{i}", {})
        o = y.get("origin", {})
        v = y.get("variant", {})
        liushen = y.get("liushen", "")
        rel = o.get("relative", "")
        gan = o.get("gan", "")
        zhi = o.get("zhi", "")
        wx = o.get("wuxing", "")
        line_char = "━━━" if o.get("line") == "⚊" else "━ ━"

        # 标记
        markers = []
        if o.get("is_subject") == True:
            markers.append("世")
        if o.get("is_object") == True:
            markers.append("应")
        if o.get("is_changed") == True:
            markers.append("动")
        if zhi and kongwang and zhi in kongwang:
            markers.append("空")
        # 月破检测
        if zhi and yuejian:
            chong_map = {"子":"午","午":"子","丑":"未","未":"丑","寅":"申","申":"寅","卯":"酉","酉":"卯","辰":"戌","戌":"辰","巳":"亥","亥":"巳"}
            if chong_map.get(zhi) == yuejian:
                markers.append("破")

        marker_str = "|".join(markers) if markers else "  "
        line_str = f"　{liushen} | {rel} {gan}{zhi}({wx}) | {line_char} | [{marker_str}]"

        # 变爻信息
        v_rel = v.get("relative", "")
        v_gan = v.get("gan", "")
        v_zhi = v.get("zhi", "")
        v_wx = v.get("wuxing", "")
        v_line = "━━━" if v.get("line") == "⚊" else "━ ━"
        if o.get("is_changed"):
            line_str += f" → 变爻 {v_rel} {v_gan}{v_zhi}({v_wx}) {v_line}"

        # 伏神
        fushen = o.get("fushen")
        if fushen:
            fs_rel = fushen.get("relative", "")
            fs_gan = fushen.get("gan", "")
            fs_zhi = fushen.get("zhi", "")
            fs_wx = fushen.get("wuxing", "")
            line_str += f"\n　　　（伏神：{fs_rel} {fs_gan}{fs_zhi}({fs_wx})）"

        lines.append(line_str)

    return "\n".join(lines)


def _shensha_str(standard: dict) -> str:
    items = standard.get("shensha", [])
    if not items:
        return "无"
    return "　".join(f"{s['name']}：{'、'.join(s['zhi'])}" for s in items)


def build_prompt(standard: dict, question: str = "") -> str:
    """从标准 JSON 构建解卦提示词。"""
    ben_types = (" · " + " · ".join(standard.get("bengua_type", []))) if standard.get("bengua_type") else ""
    bian_types = (" · " + " · ".join(standard.get("biangua_type", []))) if standard.get("biangua_type") else ""
    q = question or "未指定，请根据卦象综合解读运势。"
    return PROMPT_TPL.format(
        time=standard.get("time", ""),
        bazi=standard.get("bazi", ""),
        kongwang=standard.get("kongwang", ""),
        yuejian=standard.get("yuejian", ""),
        richen=standard.get("richen", ""),
        guagong=standard.get("guagong", ""),
        benguaming=standard.get("benguaming", ""),
        bengua_type=ben_types,
        bianguaming=standard.get("bianguaming", ""),
        bianguangtype=bian_types,
        yao_detail=_yao_detail(standard),
        shensha=_shensha_str(standard),
        question=q,
    )


def interpret_stream(
    standard: dict,
    api_key: str,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    question: str = "",
) -> Generator[str, None, None]:
    """
    流式调用 LLM API 进行 AI 解卦。

    :param standard: divicast 标准 JSON（dict 形态）
    :param api_key: LLM API Key
    :param base_url: API 地址，默认 DeepSeek
    :param model: 模型名，默认 deepseek-chat
    :param question: 用户询问的问题
    :yield: 流式生成的每个文本片段
    """
    prompt = build_prompt(standard, question)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "temperature": 0.7,
    }

    # 移除 base_url 末尾的 /v1 若已存在
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        if url.endswith("/v1"):
            url += "/chat/completions"
        else:
            url += "/v1/chat/completions"

    try:
        with httpx.Client(timeout=120) as client:
            with client.stream("POST", url, json=payload, headers=headers) as resp:
                if resp.status_code != 200:
                    error_body = resp.read().decode(errors="replace")[:500]
                    yield f"\n\n【API 错误 {resp.status_code}】{error_body}"
                    return

                for line in resp.iter_lines():
                    if not line.startswith("data: "):
                        continue
                    data_str = line[6:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue
    except Exception as e:
        yield f"\n\n【请求异常】{type(e).__name__}: {e}"


def interpret_once(
    standard: dict,
    api_key: str,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    question: str = "",
) -> str:
    """非流式解卦，一次返回完整结果。"""
    return "".join(interpret_stream(standard, api_key, base_url, model, question))
