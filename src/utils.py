from __future__ import annotations
import pandas as pd

def load_and_clean_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    required_cols = {"timestamp", "level", "service", "message"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {sorted(missing)}")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp"]).copy()

    df["level"] = df["level"].astype(str).str.strip().str.upper()
    df["service"] = df["service"].astype(str).str.strip().str.lower()
    df["message"] = df["message"].astype(str).str.strip()

    if "status_code" in df.columns:
        df["status_code"] = pd.to_numeric(df["status_code"], errors="coerce")

    return df
