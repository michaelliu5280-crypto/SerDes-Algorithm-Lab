"""Run the original final experiment and export its figures and summary CSV."""
import argparse
import csv
from pathlib import Path
import runpy
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAMES = ["success_by_channel", "mse_ratio_by_channel", "measurement_cost_by_channel",
         "post_tap_by_channel", "success_vs_noise", "mse_ratio_vs_noise"]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("reproduced"))
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    counter = iter(NAMES)
    def save_plot():
        name = next(counter)
        plt.tight_layout()
        plt.savefig(out / (name + ".png"), dpi=150, bbox_inches="tight")
        plt.close()
    old_show = plt.show
    plt.show = save_plot
    try:
        ns = runpy.run_path(str(Path(__file__).with_name("goal.py")))
    finally:
        plt.show = old_show
    rows = [dict(channel=ch, noise_sigma=sigma, **r)
            for ch, values in ns["summary_results"].items() for sigma, r in values.items()]
    with (out / "channel_sweep.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

if __name__ == "__main__":
    main()
