"""Entrypoint: run all three policies for N days, summarize, and plot.

Usage:  python run.py [n_days]
"""
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import config as cfg
from simulation import run_day


# -----------------------------------------------------------------------------
def simulate(policy_name, n_days, base_seed):
    rows, lost_total = [], 0
    for d in range(n_days):
        recs, lost, _ = run_day(policy_name, base_seed + d)
        for r in recs:
            r["day"] = d
            r["policy"] = policy_name
        rows.extend(recs)
        lost_total += lost
    df = pd.DataFrame(rows)
    df.attrs["lost_per_day"] = lost_total / n_days
    return df


# -----------------------------------------------------------------------------
def summarize(df_all):
    rows = []
    for pol, g in df_all.groupby("policy", sort=True):
        urgent = g[g["urgent"]]
        rows.append({
            "policy":            pol,
            "n_orders":          len(g),
            "mean_TAT_hr":       g["tat"].mean() / 60,
            "median_TAT_hr":     g["tat"].median() / 60,
            "p95_TAT_hr":        g["tat"].quantile(0.95) / 60,
            "mean_wait_min":     g["wait"].mean(),
            "p95_wait_min":      g["wait"].quantile(0.95),
            "pct_off_campus":    (g["lab"] != 0).mean() * 100,
            "pct_to_Tang":       (g["lab"] == 0).mean() * 100,
            "urgent_SLA_pct":    (urgent["tat"] <= 24 * 60).mean() * 100 if len(urgent) else float("nan"),
        })
    return pd.DataFrame(rows).set_index("policy")


# -----------------------------------------------------------------------------
def plot_mean_tat(summary, path):
    fig, ax = plt.subplots(figsize=(6, 4))
    summary["mean_TAT_hr"].plot.bar(ax=ax, color=["#5a6b7a", "#2dd4bf", "#0f766e"])
    ax.set_ylabel("Mean turnaround time (hours)")
    ax.set_title("Mean TAT by policy")
    ax.set_xticklabels(summary.index, rotation=0)
    fig.tight_layout(); fig.savefig(path, dpi=140); plt.close(fig)


def plot_tat_dist(df_all, path):
    fig, ax = plt.subplots(figsize=(7, 4))
    for pol, g in df_all.groupby("policy"):
        ax.hist(g["tat"] / 60, bins=60, alpha=0.45, label=pol, density=True)
    ax.set_xlabel("Turnaround time (hours)")
    ax.set_ylabel("Density")
    ax.set_title("TAT distribution by policy")
    ax.legend()
    fig.tight_layout(); fig.savefig(path, dpi=140); plt.close(fig)


def plot_routing(df_all, path):
    pivot = (df_all.assign(lab_name=df_all["lab"].map(dict(enumerate(cfg.LABS))))
             .groupby(["policy", "lab_name"]).size()
             .unstack(fill_value=0))
    pivot = pivot.div(pivot.sum(axis=1), axis=0) * 100
    pivot = pivot.reindex(columns=cfg.LABS, fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 4))
    pivot.plot.bar(ax=ax, stacked=True,
                   color=["#0f766e", "#2dd4bf", "#0891b2", "#94a3b8", "#cbd5e1"])
    ax.set_ylabel("% of orders routed")
    ax.set_title("Routing destination by policy")
    ax.legend(title="Lab", bbox_to_anchor=(1.02, 1), loc="upper left")
    ax.set_xticklabels(pivot.index, rotation=0)
    fig.tight_layout(); fig.savefig(path, dpi=140); plt.close(fig)


def plot_by_hour(df_all, path):
    df = df_all.copy()
    df["hour"] = (df["t_order"] // 60).astype(int)
    g = df.groupby(["policy", "hour"])["wait"].mean().unstack("policy")
    fig, ax = plt.subplots(figsize=(7, 4))
    g.plot(ax=ax, marker="o")
    ax.set_xlabel("Hour of day (order time)")
    ax.set_ylabel("Mean queue wait (minutes)")
    ax.set_title("Queue wait by hour of day")
    fig.tight_layout(); fig.savefig(path, dpi=140); plt.close(fig)


# -----------------------------------------------------------------------------
def main():
    n_days = int(sys.argv[1]) if len(sys.argv) > 1 else cfg.N_DAYS_DEFAULT
    print(f"Simulating {n_days} weekdays per policy...\n")

    frames = []
    for pol in ["A_baseline", "B_threshold", "C_index"]:
        print(f"  {pol} ...", flush=True)
        df = simulate(pol, n_days, base_seed=cfg.RNG_SEED)
        print(f"    served={len(df):,}  lost/day={df.attrs['lost_per_day']:.2f}")
        frames.append(df)
    df_all = pd.concat(frames, ignore_index=True)

    summary = summarize(df_all)
    print("\n=== SUMMARY ===")
    with pd.option_context("display.width", 200, "display.max_columns", 20,
                           "display.float_format", "{:0.2f}".format):
        print(summary)

    df_all.to_csv("results.csv", index=False)
    summary.to_csv("summary.csv")

    plot_mean_tat(summary,   "plot_mean_tat.png")
    plot_tat_dist(df_all,    "plot_tat_dist.png")
    plot_routing(df_all,     "plot_routing.png")
    plot_by_hour(df_all,     "plot_wait_by_hour.png")
    print("\nWrote: results.csv, summary.csv, plot_*.png")


if __name__ == "__main__":
    main()
