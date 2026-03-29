from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from st_aggrid import AgGrid, GridOptionsBuilder

from .bedrock import ask_executive_ai
from .config import DomainConfig


def render_sidebar(config: DomainConfig):
    st.sidebar.header("Configuration")
    st.sidebar.write(f"AWS Region: {config.aws_region}")
    st.sidebar.success("AWS access is provided by the App Runner instance role. No credentials needed here.")
    #st.sidebar.subheader("AWS Credentials (Required for AI Features)")
    #st.sidebar.write("Enter AWS credentials and Bedrock API key to enable AI features")
    #aws_access_key = st.sidebar.text_input("AWS Access Key ID", type="password", key="access_key")
    #aws_secret_key = st.sidebar.text_input("AWS Secret Access Key", type="password", key="secret_key")
    #bedrock_api_key = st.sidebar.text_input("AWS Bedrock API Key", type="password", key="bedrock_api_key")

    #return aws_access_key, aws_secret_key, bedrock_api_key
    return None, None, None  # Credentials are not needed for this demo since we're using the instance role


def render_file_uploads(config: DomainConfig):
    with st.expander("Data Upload", expanded=True):
        st.write(f"Upload cost data CSVs for each {config.unit_label.lower()}")
        cost_cols = st.columns(len(config.cost_upload_labels))
        cost_files = [
            col.file_uploader(label, type=["csv"], key=f"upload_{index}")
            for index, (col, label) in enumerate(
                zip(cost_cols, config.cost_upload_labels), start=1
            )
        ]
        sales_file = st.file_uploader("Upload Sales/Revenue CSV", type=["csv"], key="sales_upload")
        st.divider()
        _, btn_col = st.columns([4, 1])
        load_clicked = btn_col.button("Load Data", use_container_width=True)
    return cost_files, sales_file, load_clicked


def render_dataframe(title: str, df: pd.DataFrame, height: int = 350):
    st.header(title)
    gb = GridOptionsBuilder.from_dataframe(df)
    gb.configure_pagination(paginationAutoPageSize=True)
    gb.configure_side_bar()
    AgGrid(df, gridOptions=gb.build(), height=height)


def render_cost_visualization(cost_df: pd.DataFrame, config: DomainConfig):
    color_field = "Service" if "Service" in cost_df.columns else None
    fig = px.bar(
        cost_df,
        x="Month",
        y=config.spend_column,
        color=color_field,
        barmode="group",
        facet_col=config.unit_column if config.unit_column in cost_df.columns else None,
        title=f"Monthly {config.spend_label} by Service and {config.unit_label}",
    )
    st.plotly_chart(fig)


def render_sales_visualization(sales_df: pd.DataFrame, config: DomainConfig):
    if "Month" not in sales_df.columns or config.revenue_column not in sales_df.columns:
        return
    fig = px.line(
        sales_df,
        x="Month",
        y=config.revenue_column,
        color=config.unit_column if config.unit_column in sales_df.columns else None,
        title=f"{config.revenue_label} Over Time",
    )
    st.plotly_chart(fig)


def render_efficiency_visuals(efficiency_df: pd.DataFrame, config: DomainConfig):
    fig_cpt = px.line(
        efficiency_df,
        x="Month",
        y="Cost_Per_Transaction",
        color=config.unit_column,
        title=f"Cost Per {config.volume_label[:-1] if config.volume_label.endswith('s') else config.volume_label} by {config.unit_label}",
    )
    st.plotly_chart(fig_cpt)

    fig_cmi = px.bar(
        efficiency_df,
        x="Month",
        y="Cloud_Margin_Impact",
        color=config.unit_column,
        barmode="group",
        title=f"Cloud Margin Impact (%) by {config.unit_label}",
    )
    st.plotly_chart(fig_cmi)


def render_executive_dashboard(alerts_df: pd.DataFrame, config: DomainConfig):
    st.header(f"Strategic Performance: {config.spend_label} vs. {config.revenue_label}")

    latest_month = alerts_df["Month"].max()
    current_data = alerts_df[alerts_df["Month"] == latest_month]
    if current_data.empty:
        return

    cols = st.columns(len(current_data))
    for index, (_, row) in enumerate(current_data.iterrows()):
        aws_growth = 0.0 if pd.isna(row["AWS_Growth"]) else row["AWS_Growth"]
        rev_growth = 0.0 if pd.isna(row["Rev_Growth"]) else row["Rev_Growth"]
        with cols[index]:
            st.subheader(row[config.unit_column])
            st.metric(config.spend_label, f"${row[config.spend_column]:,.0f}", f"{aws_growth:.1f}%")
            st.metric(config.revenue_label, f"${row[config.revenue_column]:,.0f}", f"{rev_growth:.1f}%")
            if row["Alert"] == "Margin Erosion":
                st.error(f"Status: {row['Alert']}")
                st.caption(f"Costs outpaced revenue by {(aws_growth - rev_growth):.1f}%")
            else:
                st.success(f"Status: {row['Alert']}")


def render_cfo_query(
    section_title,
    placeholder_text,
    data_context_builder,
    config: DomainConfig,
    access_key,
    secret_key,
    bedrock_api_key,
):
    st.subheader(section_title)
    user_query = st.text_input(placeholder_text, key=f"cfo_query_{section_title.replace(' ', '_').lower()}")
    if not user_query:
        return

    data_context = data_context_builder()
    if not data_context:
        st.error("No data available. Please load data first.")
        return

    with st.spinner("Thinking..."):
        answer = ask_executive_ai(user_query, data_context, config, access_key, secret_key, bedrock_api_key)
    st.write(answer)