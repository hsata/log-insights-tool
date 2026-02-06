from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd

from src.utils import load_and_clean_csv


def compute_insights(df: pd.DataFrame) -> dict:
    total = len(df)
    start_time = df["timestamp"].min()
    end_time = df["timestamp"].max()

    counts_by_level = df["level"].value_counts(dropna=False).to_dict()
    error_count = int(df["level"].eq("ERROR").sum())
    error_rate = (error_count / total) if total > 0 else 0.0

    df["hour"] = df["timestamp"].dt.hour
    peak_hour = int(df["hour"].value_counts().idxmax()) if total > 0 else None

    errors_df = df[df["level"] == "ERROR"]
    errors_by_service = errors_df["service"].value_counts().head(10).to_dict()
    top_error_messages = Counter(errors_df["message"]).most_common(10)

    status_breakdown = None
    if "status_code" in df.columns:
        status_breakdown = (
            df["status_code"].dropna().astype(int).value_counts().head(10).to_dict()
        )

    return {
        "total": total,
        "start_time": start_time,
        "end_time": end_time,
        "counts_by_level": counts_by_level,
        "error_count": error_count,
        "error_rate": error_rate,
        "peak_hour": peak_hour,
        "errors_by_service": errors_by_service,
        "top_error_messages": top_error_messages,
        "status_breakdown": status_breakdown,
    }


def write_summary_report(insights: dict, out_path: Path) -> None:
    lines = []
    lines.append("LOG INSIGHTS REPORT")
    lines.append("=" * 60)
    lines.append(f"Total entries: {insights['total']}")
    lines.append(f"Time range: {insights['start_time']}  →  {insights['end_time']}")
    lines.append("")

    lines.append("Counts by level:")
    for level, count in insights["counts_by_level"].items():
        lines.append(f"  - {level}: {count}")
    lines.append("")

    lines.append(f"Error count: {insights['error_count']}")
    lines.append(f"Error rate: {insights['error_rate'] * 100:.2f}%")
    lines.append(f"Peak hour (most logs): {insights['peak_hour']}:00")
    lines.append("")

    lines.append("Top services by errors:")
    if insights["errors_by_service"]:
        for svc, count in insights["errors_by_service"].items():
            lines.append(f"  - {svc}: {count}")
    else:
        lines.append("  (no errors found)")
    lines.append("")

    lines.append("Top error messages:")
    if insights["top_error_messages"]:
        for msg, count in insights["top_error_messages"]:
            lines.append(f"  - {msg}: {count}")
    else:
        lines.append("  (no errors found)")
    lines.append("")

    if insights["status_breakdown"] is not None:
        lines.append("Top status codes:")
        for code, count in insights["status_breakdown"].items():
            lines.append(f"  - {code}: {count}")
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_top_errors_csv(df: pd.DataFrame, out_path: Path) -> None:
    errors_df = df[df["level"] == "ERROR"].copy()
    if errors_df.empty:
        pd.DataFrame(columns=["message", "count"]).to_csv(out_path, index=False)
        return

    counts = errors_df["message"].value_counts().reset_index()
    counts.columns = ["message", "count"]
    counts.head(20).to_csv(out_path, index=False)


def main():
    parser = argparse.ArgumentParser(
        description="Analyze log data from a CSV and produce insights + reports."
    )
    parser.add_argument("--input", required=True, help="Path to input CSV file")
    parser.add_argument("--outdir", default="outputs", help="Directory to write output files")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    df = load_and_clean_csv(args.input)
    insights = compute_insights(df)

    summary_path = outdir / "summary_report.txt"
    top_errors_path = outdir / "top_errors.csv"

    write_summary_report(insights, summary_path)
    write_top_errors_csv(df, top_errors_path)

    print(f"✅ Done. Wrote:\n- {summary_path}\n- {top_errors_path}")


if __name__ == "__main__":
    main()
