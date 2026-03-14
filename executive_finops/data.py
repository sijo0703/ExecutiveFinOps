from __future__ import annotations

from typing import Iterable

import pandas as pd

from .config import DomainConfig


def validate_csv(file, required_cols: set[str], label: str):
    errors = []
    try:
        df = pd.read_csv(file)
    except Exception as exc:
        return None, [f"{label}: Could not parse file - {exc}"]

    if df.empty:
        return None, [f"{label}: The file is empty (no rows of data)."]

    missing = required_cols - set(df.columns)
    if missing:
        errors.append(f"{label}: Missing required column(s): {', '.join(sorted(missing))}.")

    present = required_cols & set(df.columns)
    for col in present:
        if df[col].isna().all():
            errors.append(f"{label}: Column '{col}' exists but contains no values.")

    if errors:
        return None, errors

    warnings = [
        f"{label}: Column '{col}' has some missing values - rows may be ignored."
        for col in required_cols
        if col in df.columns and df[col].isna().any()
    ]
    return df, warnings


def build_required_columns(config: DomainConfig) -> tuple[set[str], set[str]]:
    cost_required = {"Month", config.spend_column}
    sales_required = {
        "Month",
        config.unit_column,
        config.revenue_column,
        config.volume_column,
    }
    return cost_required, sales_required


def build_cost_file_map(cost_files: Iterable, config: DomainConfig) -> list[tuple[object, str]]:
    return list(zip(cost_files, config.cost_upload_labels))


def load_uploaded_datasets(cost_files: Iterable, sales_file, config: DomainConfig):
    cost_required, sales_required = build_required_columns(config)
    all_errors: list[str] = []
    all_warnings: list[str] = []
    cost_frames: list[pd.DataFrame] = []

    for uploaded_file, unit_name in build_cost_file_map(cost_files, config):
        if uploaded_file is None:
            continue
        df, messages = validate_csv(uploaded_file, cost_required, f"{unit_name}")
        if df is None:
            all_errors.extend(messages)
            continue
        df[config.unit_column] = unit_name.replace(" Cost CSV", "")
        cost_frames.append(df)
        all_warnings.extend(messages)

    sales_df = None
    if sales_file is not None:
        sales_df, messages = validate_csv(sales_file, sales_required, "Sales/Revenue CSV")
        if sales_df is None:
            all_errors.extend(messages)
        else:
            all_warnings.extend(messages)

    cost_df = pd.concat(cost_frames, ignore_index=True) if cost_frames else None
    return cost_df, sales_df, all_errors, all_warnings