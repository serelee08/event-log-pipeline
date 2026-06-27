"""
visualize.py
Turns the analysis results into PNG charts saved under output/.

Note: we force matplotlib's "Agg" backend because this runs inside a
container with no display. Without this, matplotlib tries to open a GUI
window and crashes.
"""

import pathlib

import matplotlib
matplotlib.use("Agg")            # headless: render straight to file, no GUI
import matplotlib.pyplot as plt

OUTPUT_DIR = pathlib.Path(__file__).parent.parent / "output"


def _save(fig, name: str) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / name
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"[viz] saved {path}")


def chart_events_by_type(by_type: list[tuple]) -> None:
    labels = [row[0] for row in by_type]
    values = [row[1] for row in by_type]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(labels, values, color="#14B8A6")
    ax.set_title("Events by type")
    ax.set_xlabel("event type")
    ax.set_ylabel("count")
    _save(fig, "events_by_type.png")


def chart_events_by_hour(by_hour: list[tuple]) -> None:
    hours = [row[0] for row in by_hour]
    values = [row[1] for row in by_hour]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(hours, values, marker="o", color="#14B8A6")
    ax.set_title("Events by hour")
    ax.set_xlabel("hour of day")
    ax.set_ylabel("count")
    ax.set_xticks(range(0, 24, 2))
    ax.grid(True, alpha=0.3)
    _save(fig, "events_by_hour.png")


def chart_error_ratio(error_ratio: float) -> None:
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.pie(
        [error_ratio, 1 - error_ratio],
        labels=["error", "non-error"],
        autopct="%1.1f%%",
        colors=["#EF4444", "#14B8A6"],
        startangle=90,
    )
    ax.set_title("Error event ratio")
    _save(fig, "error_ratio.png")


def render_all(results: dict) -> None:
    chart_events_by_type(results["by_type"])
    chart_events_by_hour(results["by_hour"])
    chart_error_ratio(results["error_ratio"])
