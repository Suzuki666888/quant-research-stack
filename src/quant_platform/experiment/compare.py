"""
实验对比：加载两个实验的元数据与汇总指标，返回并排对比
"""
from typing import Any, Optional

from quant_platform.data import get_metadata_store


def compare_experiments(
    experiment_id_a: str,
    experiment_id_b: str,
) -> dict[str, Any]:
    """
    对比两个实验的元数据与 summary_metrics。
    返回 { "a": 实验A 完整记录, "b": 实验B 完整记录, "comparison": { 指标: { "a": v, "b": v, "diff": b-a } } }。
    """
    store = get_metadata_store()
    rec_a = store.get_experiment(experiment_id_a)
    rec_b = store.get_experiment(experiment_id_b)
    if rec_a is None:
        return {"error": f"Experiment not found: {experiment_id_a}"}
    if rec_b is None:
        return {"error": f"Experiment not found: {experiment_id_b}"}
    metrics_a = rec_a.get("summary_metrics") or {}
    metrics_b = rec_b.get("summary_metrics") or {}
    comparison = {}
    all_keys = set(metrics_a.keys()) | set(metrics_b.keys())
    for k in all_keys:
        va = metrics_a.get(k)
        vb = metrics_b.get(k)
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            comparison[k] = {"a": va, "b": vb, "diff": vb - va}
        else:
            comparison[k] = {"a": va, "b": vb}
    return {
        "a": rec_a,
        "b": rec_b,
        "comparison": comparison,
    }
