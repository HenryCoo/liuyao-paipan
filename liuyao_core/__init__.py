# -*- coding: utf-8 -*-
"""liuyao-unified：三家开源项目整合的一体化六爻排盘引擎 + AI 解卦。"""
from .calendar import PillarReport, compute_pillars
from .engine import (
    ENGINE_VERSION,
    METHOD_COIN,
    METHOD_HEXCODE,
    METHOD_LINES,
    METHOD_MANUAL,
    CastResult,
    cast,
)
from .interpreter import build_prompt, interpret_once, interpret_stream
from .render import render_html, render_text

__all__ = [
    "cast",
    "CastResult",
    "compute_pillars",
    "PillarReport",
    "render_html",
    "render_text",
    "build_prompt",
    "interpret_once",
    "interpret_stream",
    "ENGINE_VERSION",
    "METHOD_COIN",
    "METHOD_MANUAL",
    "METHOD_LINES",
    "METHOD_HEXCODE",
]

__version__ = ENGINE_VERSION
