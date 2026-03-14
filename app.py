import streamlit as st
import pandas as pd
import re
from html import escape

from executive_finops.analytics import (
    build_forecast_window,
    build_unit_metrics,
    calculate_margin_alerts,
    compute_cloud_efficiency,
    summarize_latest_period,
)
from executive_finops.bedrock import build_forecast_prompt, get_executive_briefing, invoke_bedrock
from executive_finops.config import DEFAULT_DOMAIN_CONFIG
from executive_finops.data import build_required_columns, load_uploaded_datasets
from executive_finops.ui import (
    render_cfo_query,
    render_cost_visualization,
    render_dataframe,
    render_efficiency_visuals,
    render_executive_dashboard,
    render_file_uploads,
    render_sales_visualization,
    render_sidebar,
)


CONFIG = DEFAULT_DOMAIN_CONFIG


def _collapse_fragmented_lines(text):
    lines = text.split("\n")
    merged_lines = []
    buffer = []

    def flush_buffer():
        nonlocal buffer
        if not buffer:
            return
        fragment = "".join(buffer)
        merged_lines.append(fragment)
        buffer = []

    for line in lines:
        stripped = line.strip()
        if stripped and len(stripped) <= 2 and re.fullmatch(r"[A-Za-z0-9$%.,()\-]+", stripped):
            buffer.append(stripped)
            continue

        flush_buffer()
        merged_lines.append(line)

    flush_buffer()
    return "\n".join(merged_lines)


def _format_forecast_text(text):
    if not isinstance(text, str):
        return str(text)

    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _collapse_fragmented_lines(cleaned)

    # Rejoin artifacts like "T\nh\ne\n..." into a single word.
    cleaned = re.sub(
        r"(?:\b[A-Za-z0-9$%.,()\-]\b\s*){4,}",
        lambda match: "".join(re.findall(r"[A-Za-z0-9$%.,()\-]", match.group(0))) + " ",
        cleaned,
    )

    # Add missing spaces after punctuation when text is glued together.
    cleaned = re.sub(r"([.,!?;:])(?=[A-Za-z])", r"\1 ", cleaned)
    cleaned = re.sub(r"(?<=\d)(?=[A-Za-z$])", " ", cleaned)
    cleaned = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", cleaned)
    cleaned = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", cleaned)
    cleaned = re.sub(r"(?<=[A-Za-z])(?=\$?\d)", " ", cleaned)

    # Collapse repeated whitespace while keeping paragraph breaks.
    cleaned = re.sub(r"[^\S\n]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    return cleaned.strip()


def store_loaded_data(cost_df, sales_df, warnings):
    if cost_df is not None:
        st.session_state["cost_df"] = cost_df
    if sales_df is not None:
        st.session_state["sales_df"] = sales_df
    for warning in warnings:
        st.warning(f"Warning: {warning}")
    if cost_df is not None or sales_df is not None:
        st.success("Data loaded successfully.")
    else:
        st.warning("No files were uploaded. Please upload at least one CSV.")


def render_loaded_data():
    if "cost_df" in st.session_state:
        render_dataframe("AWS Cost Data", st.session_state["cost_df"], height=400)
        render_cost_visualization(st.session_state["cost_df"], CONFIG)

    if "sales_df" in st.session_state:
        render_dataframe("Sales/Revenue Data", st.session_state["sales_df"], height=400)
        render_sales_visualization(st.session_state["sales_df"], CONFIG)


def render_efficiency_section():
    required_cost, required_sales = build_required_columns(CONFIG)
    cost_df = st.session_state.get("cost_df")
    sales_df = st.session_state.get("sales_df")

    if cost_df is None or sales_df is None:
        return None
    if not required_cost.union({CONFIG.unit_column}).issubset(cost_df.columns):
        return None
    if not required_sales.issubset(sales_df.columns):
        return None

    st.header("Cloud Efficiency Metrics")
    efficiency_df = compute_cloud_efficiency(cost_df, sales_df, CONFIG)
    st.session_state["efficiency_df"] = efficiency_df
    st.session_state["master_df"] = efficiency_df.copy()

    render_dataframe("Efficiency Data", efficiency_df)
    render_efficiency_visuals(efficiency_df, CONFIG)
    return efficiency_df


def render_alerts_and_portal(master_df, aws_access_key, aws_secret_key, bedrock_api_key):
    st.write(f"### Monthly Performance by {CONFIG.unit_label}")
    st.dataframe(master_df.style.highlight_max(axis=0, subset=["Cloud_Margin_Impact"], color="red"))

    st.header("Margin Alert Analysis")
    alerts_df = calculate_margin_alerts(
        master_df[["Month", CONFIG.unit_column, CONFIG.spend_column, CONFIG.revenue_column]].copy(),
        CONFIG,
    )
    st.dataframe(
        alerts_df.style.apply(
            lambda col: [
                "background-color: #ffe0e0" if value == "Margin Erosion" else "background-color: #e0ffe0"
                for value in col
            ]
            if col.name == "Alert"
            else ["" for _ in col],
            axis=0,
        )
    )

    render_executive_dashboard(alerts_df, CONFIG)

    st.header("Executive Strategy Portal")
    summary = summarize_latest_period(master_df, CONFIG)
    latest_period = pd.to_datetime(summary["latest_period"], errors="coerce")
    latest_period_label = (
        latest_period.strftime("%B %Y") if not pd.isna(latest_period) else str(summary["latest_period"])
    )
    st.caption(f"KPIs reflect data from the latest available month: {latest_period_label}")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(
            "Overall Cloud Margin Impact",
            f"{summary['overall_margin_impact']:.2f}%",
            None if summary["margin_delta"] is None else f"{summary['margin_delta']:+.2f}%",
        )
    with col2:
        st.metric(f"Top Growth {CONFIG.unit_label}", str(summary["top_growth_unit"]))
    with col3:
        st.metric("Avg. Cost per Transaction", f"${summary['avg_cost_per_txn']:.2f}")

    render_cfo_query(
        "Ask the Strategic CFO",
        "e.g., 'Which business unit is losing efficiency as we scale?'",
        lambda: master_df.to_string(index=False) if master_df is not None else None,
        CONFIG,
        aws_access_key,
        aws_secret_key,
        bedrock_api_key,
    )


def render_briefings(aws_access_key, aws_secret_key, bedrock_api_key):
    st.header("Strategic CFO Briefings")
    if not st.button("Generate Strategic CFO Briefings"):
        return

    cost_df = st.session_state.get("cost_df")
    sales_df = st.session_state.get("sales_df")
    if cost_df is None or sales_df is None:
        st.error("Please load both cost and sales data first.")
        return
    if not {CONFIG.unit_column, CONFIG.spend_column, "Month"}.issubset(cost_df.columns):
        st.error(f"Cost data must include {CONFIG.unit_column}, Month, and {CONFIG.spend_column} columns.")
        return
    if not {CONFIG.unit_column, CONFIG.revenue_column, "Month"}.issubset(sales_df.columns):
        st.error(f"Sales data must include {CONFIG.unit_column}, Month, and {CONFIG.revenue_column} columns.")
        return

    unit_metrics = build_unit_metrics(cost_df, sales_df, CONFIG)
    if not unit_metrics:
        st.error("No matching business units found across cost and sales data.")
        return

    with st.spinner("Generating strategic briefings..."):
        for unit in unit_metrics:
            briefing = get_executive_briefing(
                unit_name=unit["unit_name"],
                spend=unit["spend"],
                revenue=unit["revenue"],
                growth_rate=unit["growth_rate"],
                config=CONFIG,
                access_key=aws_access_key,
                secret_key=aws_secret_key,
                bedrock_api_key=bedrock_api_key,
            )
            st.subheader(unit["unit_name"])
            st.caption(
                f"Spend: ${unit['spend']:,.2f} | Revenue: ${unit['revenue']:,.2f} | Growth: {unit['growth_rate']:.2f}%"
            )
            st.write(briefing)


def render_forecast(aws_access_key, aws_secret_key, bedrock_api_key):
    if not st.button("Generate Forecast"):
        return

    cost_df = st.session_state.get("cost_df")
    sales_df = st.session_state.get("sales_df")
    if cost_df is None and sales_df is None:
        st.error("Please load data first.")
        return

    forecast_label, forecast_months_str = build_forecast_window(
        cost_df,
        sales_df,
        CONFIG.forecast_horizon_months,
    )
    prompt = build_forecast_prompt(cost_df, sales_df, forecast_label, forecast_months_str, CONFIG)

    with st.spinner("Generating forecast..."):
        forecast = invoke_bedrock(prompt, CONFIG, aws_access_key, aws_secret_key, bedrock_api_key)

    st.markdown(
        (
            "<div style='white-space: nowrap; font-size: 1.1rem; font-weight: 600; margin-bottom: 0.5rem;'>"
            f"AWS Cost and Sales Forecast for Next {CONFIG.forecast_horizon_months} Months ({forecast_label})"
            "</div>"
        ),
        unsafe_allow_html=True,
    )
    formatted_forecast = _format_forecast_text(forecast)
    st.markdown(
        f"<div style='white-space: pre-wrap; line-height: 1.6;'>{escape(formatted_forecast)}</div>",
        unsafe_allow_html=True,
    )


def main():
    st.title(CONFIG.app_title)

    aws_access_key, aws_secret_key, bedrock_api_key = render_sidebar(CONFIG)
    cost_files, sales_file, load_clicked = render_file_uploads(CONFIG)
    if load_clicked:
        cost_df, sales_df, errors, warnings = load_uploaded_datasets(cost_files, sales_file, CONFIG)
        if errors:
            for error in errors:
                st.error(f"Error: {error}")
        else:
            store_loaded_data(cost_df, sales_df, warnings)

    render_loaded_data()
    master_df = render_efficiency_section()

    if master_df is None:
        master_df = st.session_state.get("master_df")
    if master_df is not None and not master_df.empty:
        render_alerts_and_portal(master_df, aws_access_key, aws_secret_key, bedrock_api_key)

    render_briefings(aws_access_key, aws_secret_key, bedrock_api_key)
    render_forecast(aws_access_key, aws_secret_key, bedrock_api_key)


if __name__ == "__main__":
    main()