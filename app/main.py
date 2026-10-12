"""入口：加载配置与状态，启动服务；也支持单次轮询与命令行预测。"""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import engine, server, store
from .util import now_cst

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "config.json")


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _print_prediction(view: dict) -> None:
    pred = view.get("prediction", {})
    print("=" * 56)
    print("  Tibo 重置雷达 · 预测摘要")
    print("=" * 56)
    stats = view.get("stats", {})
    print(f"  近 90 天额度重置：{stats.get('resets_90d_label') or '-'}   发卡：{stats.get('cards_90d_label') or '-'}")
    print(f"  重置间隔中位数：{stats.get('median_interval_days') or '-'} 天   上次重置：{stats.get('last_reset_label') or '-'}")
    print("-" * 56)
    if pred.get("mode") == "announced":
        print(f"  状态：Tibo 已宣布新的重置")
        print(f"  窗口：{pred.get('window_label')}")
    elif pred.get("sample_size", 0) >= 3:
        print(f"  当前阶段：{pred.get('phase')}（距上次 {pred.get('elapsed_days')} 天）")
        print(f"  预测窗口：{pred.get('window_label')}")
        probs = pred.get("probabilities", {})
        print(f"  概率：24h {probs.get('h24')} · 48h {probs.get('h48')} · 72h {probs.get('h72')} · 7d {probs.get('d7')}")
    else:
        print("  历史样本不足，暂不给出预测。")
    print("-" * 56)
    print(f"  数据源：{view.get('source', {}).get('name')}  更新于 {now_cst().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 56)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tibo Reset Radar - 实时检测与预测 Codex 额度重置")
    parser.add_argument("--once", action="store_true", help="立即轮询一次并打印结果后退出")
    parser.add_argument("--predict", action="store_true", help="仅基于本地缓存打印预测")
    parser.add_argument("--host", default=None, help="覆盖监听地址")
    parser.add_argument("--port", type=int, default=None, help="覆盖监听端口")
    args = parser.parse_args(argv)

    config = load_config()
    if args.host:
        config["host"] = args.host
    if args.port:
        config["port"] = args.port
    state = store.load_state()

    if args.predict:
        _print_prediction(engine.build_view(state))
        return 0

    if args.once:
        engine.poll(state, config)
        _print_prediction(engine.build_view(state))
        return 0

    server.serve(config, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
