"""
命令行入口：quant-platform run-experiment / run-pipeline 等
"""
import argparse
import sys
from pathlib import Path


def _project_root() -> Path:
    """项目根目录（含 config/、reports/ 的目录）。"""
    # cli.py 在 src/quant_platform/ 下，项目根为 parents[2]
    return Path(__file__).resolve().parents[2]


def cmd_run_experiment(args: argparse.Namespace) -> int:
    from quant_platform.experiment.runner import run_experiment
    from quant_platform.experiment.config_loader import run_experiment_from_config

    root = _project_root()
    config_dir = root / "config"
    report_dir = root / "reports"
    if args.config:
        result = run_experiment_from_config(
            args.config,
            experiment_id=args.experiment_id,
            report_dir=report_dir,
        )
    else:
        result = run_experiment(
            experiment_id=args.experiment_id,
            date_range=(args.start, args.end),
            assets=args.assets.split(",") if args.assets else None,
            signal_config_path=config_dir / "signal_example.yaml" if args.signal_config else None,
            cost_config_path=config_dir / "cost_default.yaml" if args.cost_config else None,
            report_dir=report_dir,
        )
    if "error" in result:
        print("Error:", result["error"], file=sys.stderr)
        return 1
    print("experiment_id:", result.get("experiment_id"))
    print("report_path:", result.get("report_path"))
    if result.get("metrics"):
        for k, v in result["metrics"].items():
            print(f"  {k}: {v}")
    return 0


def cmd_run_pipeline(args: argparse.Namespace) -> int:
    from quant_platform.pipeline import run_pipeline

    root = _project_root()
    config_path = Path(args.config) if args.config else root / "config" / "pipeline_example.yaml"
    result = run_pipeline(config_path=config_path, experiment_id=args.experiment_id)
    print("Pipeline result:", result)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="quant-platform", description="研究级量化策略平台 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    # run-experiment
    p_exp = sub.add_parser("run-experiment", help="运行端到端实验")
    p_exp.add_argument("--config", "-c", help="实验配置 YAML 路径")
    p_exp.add_argument("--experiment-id", help="指定实验 ID")
    p_exp.add_argument("--start", default="2022-01-01", help="开始日期")
    p_exp.add_argument("--end", default="2024-12-31", help="结束日期")
    p_exp.add_argument("--assets", help="资产列表，逗号分隔，如 BTCUSDT,AAPL")
    p_exp.add_argument("--signal-config", action="store_true", help="使用 config/signal_example.yaml")
    p_exp.add_argument("--cost-config", action="store_true", help="使用 config/cost_default.yaml")
    p_exp.set_defaults(func=cmd_run_experiment)

    # run-pipeline
    p_pipe = sub.add_parser("run-pipeline", help="运行数据流水线")
    p_pipe.add_argument("--config", help="流水线配置 YAML 路径")
    p_pipe.add_argument("--experiment-id", help="实验 ID")
    p_pipe.set_defaults(func=cmd_run_pipeline)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
