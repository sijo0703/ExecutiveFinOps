from __future__ import annotations

import pandas as pd

from .config import DomainConfig


def compute_growth_rate(values):
    if len(values) < 2:
        return 0.0
    previous = float(values[-2])
    current = float(values[-1])
    if previous == 0:
        return 0.0
    return ((current - previous) / previous) * 100


def build_unit_metrics(cost_df: pd.DataFrame, sales_df: pd.DataFrame, config: DomainConfig):
    metrics = []
    cost_data = cost_df.copy()
    sales_data = sales_df.copy()

    cost_data["Month"] = pd.to_datetime(cost_data["Month"], errors="coerce")
    sales_data["Month"] = pd.to_datetime(sales_data["Month"], errors="coerce")

    unit_values = sorted(
        set(cost_data[config.unit_column].dropna().unique())
        & set(sales_data[config.unit_column].dropna().unique())
    )

    for unit_name in unit_values:
        unit_cost = cost_data[cost_data[config.unit_column] == unit_name].sort_values("Month")
        unit_sales = sales_data[sales_data[config.unit_column] == unit_name].sort_values("Month")
        if unit_cost.empty or unit_sales.empty:
            continue

        metrics.append(
            {
                "unit_name": unit_name,
                "spend": float(unit_cost[config.spend_column].iloc[-1]),
                "revenue": float(unit_sales[config.revenue_column].iloc[-1]),
                "growth_rate": compute_growth_rate(unit_sales[config.revenue_column].tolist()),
            }
        )

    return metrics


def compute_cloud_efficiency(cost_df: pd.DataFrame, sales_df: pd.DataFrame, config: DomainConfig):
    master_df = pd.merge(cost_df, sales_df, on=["Month", config.unit_column])
    master_df["Cost_Per_Transaction"] = master_df[config.spend_column] / master_df[config.volume_column]
    master_df["Cloud_Margin_Impact"] = (master_df[config.spend_column] / master_df[config.revenue_column]) * 100
    return master_df


def calculate_margin_alerts(df: pd.DataFrame, config: DomainConfig):
    alert_df = df.sort_values([config.unit_column, "Month"]).copy()
    alert_df["AWS_Growth"] = alert_df.groupby(config.unit_column)[config.spend_column].pct_change() * 100
    alert_df["Rev_Growth"] = alert_df.groupby(config.unit_column)[config.revenue_column].pct_change() * 100
    alert_df["Alert"] = alert_df.apply(
        lambda row: "Margin Erosion" if row["AWS_Growth"] > row["Rev_Growth"] else "Healthy Scaling",
        axis=1,
    )
    return alert_df


def build_forecast_window(cost_df: pd.DataFrame | None, sales_df: pd.DataFrame | None, months: int):
    all_months = []
    for df in (cost_df, sales_df):
        if df is None or "Month" not in df.columns:
            continue
        all_months.extend(pd.to_datetime(df["Month"], errors="coerce").dropna().tolist())

    if not all_months:
        return "Next 3 Months", "the next 3 months"

    last_month = max(all_months)
    forecast_months = pd.date_range(start=last_month, periods=months + 1, freq="MS")[1:]
    label = f"{forecast_months[0].strftime('%B %Y')} - {forecast_months[-1].strftime('%B %Y')}"
    month_list = ", ".join(month.strftime("%B %Y") for month in forecast_months)
    return label, month_list


def summarize_latest_period(master_df: pd.DataFrame, config: DomainConfig):
    latest_period = master_df["Month"].max()
    latest_df = master_df[master_df["Month"] == latest_period]
    previous_periods = sorted(master_df["Month"].dropna().unique())

    overall_margin_impact = latest_df["Cloud_Margin_Impact"].mean()
    avg_cost_per_txn = latest_df["Cost_Per_Transaction"].mean()

    prev_margin = None
    if len(previous_periods) >= 2:
        previous_period = previous_periods[-2]
        prev_df = master_df[master_df["Month"] == previous_period]
        if not prev_df.empty:
            prev_margin = prev_df["Cloud_Margin_Impact"].mean()

    margin_delta = None if prev_margin is None else overall_margin_impact - prev_margin

    if len(previous_periods) >= 2:
        previous_period = previous_periods[-2]
        prev_revenue = (
            master_df[master_df["Month"] == previous_period]
            .groupby(config.unit_column, as_index=False)[config.revenue_column]
            .sum()
            .rename(columns={config.revenue_column: "Revenue_Previous"})
        )
        latest_revenue = (
            latest_df.groupby(config.unit_column, as_index=False)[config.revenue_column]
            .sum()
            .rename(columns={config.revenue_column: "Revenue_Latest"})
        )
        growth_df = pd.merge(latest_revenue, prev_revenue, on=config.unit_column, how="inner")
        growth_df = growth_df[growth_df["Revenue_Previous"] != 0]
        if not growth_df.empty:
            growth_df["Revenue_Growth_Rate"] = (
                (growth_df["Revenue_Latest"] - growth_df["Revenue_Previous"])
                / growth_df["Revenue_Previous"]
            ) * 100
            top_growth_unit = growth_df.sort_values("Revenue_Growth_Rate", ascending=False).iloc[0][config.unit_column]
        else:
            top_growth_unit = (
                latest_df.groupby(config.unit_column, as_index=False)[config.revenue_column]
                .sum()
                .sort_values(config.revenue_column, ascending=False)
                .iloc[0][config.unit_column]
            )
    else:
        top_growth_unit = (
            latest_df.groupby(config.unit_column, as_index=False)[config.revenue_column]
            .sum()
            .sort_values(config.revenue_column, ascending=False)
            .iloc[0][config.unit_column]
        )

    return {
        "latest_period": latest_period,
        "latest_df": latest_df,
        "overall_margin_impact": overall_margin_impact,
        "margin_delta": margin_delta,
        "top_growth_unit": top_growth_unit,
        "avg_cost_per_txn": avg_cost_per_txn,
    }