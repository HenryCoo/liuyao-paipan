# liuyao-unified · 一体化六爻排盘

整合 GitHub 上三个优秀开源项目之长，做成一个**开箱即用、可编程、可校验**的六爻系统：

| 来源项目 | 贡献 |
|---|---|
| [wangsquirrel/divicast](https://github.com/wangsquirrel/divicast) | 排盘内核（纳甲/六亲/世应/六神/伏神/神煞）+ 标准 JSON（LLM 友好） |
| [yaomancy/liuyao-engine](https://github.com/yaomancy/liuyao-engine) | 双历法交叉校验 + seed 可复现的确定性理念 |
| [amanotaiga/liuyao](https://github.com/amanotaiga/liuyao) | Gradio 可视化排盘 + 多种起卦方式的产品形态 |

## 特性

- **四种起卦方式**：铜钱摇卦（真随机 / seed 可复现）、手动摇卦结果、六爻数值（6/7/8/9）、卦码+动爻
- **完整排盘**：本卦/变卦、卦宫、世应、六亲、纳甲干支、五行、六神、伏神、旬空、月破、14 种神煞、卦身/床帐/香闺、六合/六冲/游魂/归魂
- **双历法交叉校验**（核心差异点）：每一卦都用 `tyme4py` 与 `lunar_python` 独立计算四柱并对拍；
  遇到**节气交界**或**晚子时（23 点换日之争）**会明确告警，并可一键切换主历法或子正换日流派
- **三种使用方式**：Web 界面（Gradio）、命令行（CLI）、Python 库（API）
- **标准 JSON 输出**：`meta`（引擎/方式/告警）+ `calendar_check`（双历法对拍）+ `reading`（完整排盘），直接喂给大模型

## 安装

```bash
pip install -r requirements.txt
```

## 快速开始

### Web 界面

```bash
python app.py
# 浏览器打开 http://127.0.0.1:7860
```

### 命令行

```bash
python cli.py --method coin --seed 42                        # 可复现铜钱卦
python cli.py --method manual --cnts 2,1,3,2,1,2 --when "2026-07-19 15:00"
python cli.py --method hexcode --bits 011010 --moving 4,5,6 --json out.json
```

### Python API

```python
import datetime
from liuyao_core import cast, render_html

r = cast("manual", cnts=[2, 1, 3, 2, 1, 2], when=datetime.datetime(2026, 7, 19, 15, 0, 0))

print(r.standard["benguaming"], "->", r.standard["bianguaming"])  # 井 -> 坎
print(r.meta["warnings"])        # 历法告警（如有）
j = r.to_json_dict()             # LLM 友好 JSON
html = render_html(r)            # 可视化排盘 HTML
```

## 历法校验说明

六爻排盘的准确性高度依赖历法换算。本系统发现两类真实存在的分歧，**不替你隐瞒，而是显式呈现**：

1. **晚子时（23:00–24:00）日柱**：「子初换日」与「子正换日」两派不同 → 告警并可用
   `late_zi_same_day=True` 或切换 `calendar="lunar_python"` 对齐师承。
2. **节气交界（精确到分钟）**：不同历法库对节气交节的分钟判断可能差 1–2 分钟 → 告警提示核对真太阳时。

校验一致时，输出 `calendar_check.consistent = true`。

## 项目结构

```
liuyao_unified/
├── liuyao_core/
│   ├── calendar.py   # 双历法四柱 + 交叉校验
│   ├── engine.py     # 统一起卦引擎（四种方式 → CastResult）
│   └── render.py     # HTML / 纯文本排盘渲染
├── app.py            # Gradio Web 界面
├── cli.py            # 命令行
└── requirements.txt
```

## 免责声明

仅供学习与传统文化交流，不构成任何形式的结果预测或决策建议。请勿用于诈骗、迷信宣传或非法活动。
