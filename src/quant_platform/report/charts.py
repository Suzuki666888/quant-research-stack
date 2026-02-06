"""
统一风格图表：净值、回撤、IC、归因柱状图
"""
from pathlib import Path
from typing import Optional, List

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# 统一风格
try:
    plt.style.use("seaborn-v0_8-whitegrid")
except OSError:
    plt.style.use("seaborn-whitegrid")
FONT = {"family": "sans-serif", "size": 10}
plt.rc("font", **FONT)


def plot_nav(
    nav: pd.Series,
    title: str = "净值曲线",
    path: Optional[Path] = None,
) -> None:
    fig, ax = plt.subplots(figsize=(8, 4))
    nav = nav.dropna()
    if not nav.empty:
        (nav / nav.iloc[0]).plot(ax=ax)
    ax.set_title(title)
    ax.set_ylabel("净值")
    ax.legend(loc="best")
    if path:
        fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_drawdown(
    nav: pd.Series,
    title: str = "回撤曲线",
    path: Optional[Path] = None,
) -> None:
    fig, ax = plt.subplots(figsize=(8, 4))
    nav = nav.dropna()
    if len(nav) > 0:
        cum = nav / nav.iloc[0]
        run_max = cum.cummax()
        dd = (cum - run_max) / run_max
        dd.plot(ax=ax)
    ax.set_title(title)
    ax.set_ylabel("回撤")
    if path:
        fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_ic_series(
    ic_series: pd.Series,
    title: str = "IC 序列",
    path: Optional[Path] = None,
) -> None:
    fig, ax = plt.subplots(figsize=(8, 4))
    ic_series = ic_series.dropna()
    if not ic_series.empty:
        ic_series.plot(ax=ax)
        ax.axhline(y=0, color="gray", linestyle="--")
    ax.set_title(title)
    ax.set_ylabel("IC")
    if path:
        fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_attribution_bars(
    attribution_dict: dict,
    title: str = "归因贡献",
    path: Optional[Path] = None,
) -> None:
    fig, ax = plt.subplots(figsize=(6, 4))
    names = list(attribution_dict.keys())
    values = list(attribution_dict.values())
    ax.bar(names, values)
    ax.set_title(title)
    ax.set_ylabel("贡献")
    plt.xticks(rotation=45, ha="right")
    if path:
        fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
