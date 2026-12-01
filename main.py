"""Einstiegspunkt.

Nutzung:
    python main.py sample     # Beispieldaten nach data/sample.csv schreiben
    python main.py backtest   # Backtest mit Trainings-/Testaufteilung
    python main.py paper      # Paper-Trading-Simulation mit Trade-Log
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from tradingbot.config import load_config  # noqa: E402
from tradingbot.data import load_csv, make_sample  # noqa: E402
from tradingbot.engine import run  # noqa: E402


def print_metrics(title: str, m: dict) -> None:
    print(f"\n== {title} ==")
    for k, v in m.items():
        print(f"  {k:18s} {v:10.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Trading-Bot MVP (nur Paper/Simulation)")
    parser.add_argument("command", choices=["sample", "backtest", "paper"])
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    if Path("STOP").exists():
        print("Kill-Switch aktiv (Datei STOP vorhanden). Abbruch.")
        return

    cfg = load_config(args.config)
    csv = Path(cfg["data"]["csv_path"])

    if args.command == "sample":
        csv.parent.mkdir(parents=True, exist_ok=True)
        make_sample().reset_index().to_csv(csv, index=False)
        print(f"Beispieldaten geschrieben: {csv}")
        return

    if not csv.exists():
        print(f"{csv} fehlt. Erst 'python main.py sample' ausführen oder eigene CSV angeben.")
        return
    df = load_csv(csv)

    if args.command == "backtest":
        split = int(len(df) * cfg["data"]["train_ratio"])
        train, test = run(df.iloc[:split], cfg), run(df.iloc[split:], cfg)
        print_metrics("Training", train.metrics())
        print_metrics("Test (ungesehene Daten)", test.metrics())
        Path("reports").mkdir(exist_ok=True)
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            ax = test.equity_curve.plot(title="Equity-Kurve (Testzeitraum)", figsize=(10, 4))
            ax.set_ylabel("Konto")
            plt.tight_layout()
            plt.savefig("reports/equity_test.png")
            print("\nEquity-Kurve: reports/equity_test.png")
        except ImportError:
            print("\nmatplotlib fehlt, keine Grafik erstellt.")
        print("\nHinweis: Ein Backtest-Ergebnis ist keine Garantie für echte Gewinne.")

    elif args.command == "paper":
        logging.basicConfig(level=logging.INFO, format="[PAPER] %(message)s")
        result = run(df, cfg)
        print_metrics("Paper-Simulation", result.metrics())


if __name__ == "__main__":
    main()
