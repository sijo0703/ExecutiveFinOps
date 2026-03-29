from __future__ import annotations

import json
import os

import boto3

from .config import DomainConfig


def invoke_bedrock(prompt: str, config: DomainConfig, access_key=None, secret_key=None, bedrock_api_key=None):
    try:
        '''if bedrock_api_key:
            os.environ["AWS_BEARER_TOKEN_BEDROCK"] = bedrock_api_key

        if not access_key or not secret_key:
            return (
                "Please enter your AWS Access Key ID and Secret Access Key in the sidebar to use AI features. "
                "Bedrock API key input is captured but this app currently invokes Bedrock using boto3 IAM credentials."
            )'''
        #code below assumes the app is running on an AWS instance with an appropriate IAM role for Bedrock access, so we don't require credentials to be entered in the UI for this demo
        #Begin Sujan
        if access_key and secret_key:
            session = boto3.Session(
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=config.aws_region,
        )
        else:
            session = boto3.Session(region_name=config.aws_region)
        #End Sujan
        client = session.client("bedrock-runtime", region_name=config.aws_region)

        body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,
                "messages": [{"role": "user", "content": prompt}],
                "top_p": 0.7,
            }
        )

        response = client.invoke_model(
            modelId=config.model_id,
            body=body,
            contentType="application/json",
            accept="application/json",
        )
        response_body = json.loads(response["body"].read())
        return response_body["content"][0]["text"]
    except Exception as exc:
        return f"Error invoking Bedrock: {exc}. Please check your AWS credentials, Bedrock API key, and Bedrock access."


def ask_executive_ai(
    query: str,
    data_context: str,
    config: DomainConfig,
    access_key=None,
    secret_key=None,
    bedrock_api_key=None,
):
    prompt = f"""
You are a {config.executive_persona}. Review the following performance data for this business domain:
{data_context}

User Question: {query}

Provide a concise, high-level executive answer. Focus on {config.executive_focus}.
Do not mention low-level cloud service names unless they materially change the business recommendation.
"""
    return invoke_bedrock(prompt, config, access_key, secret_key, bedrock_api_key)


def get_executive_briefing(
    unit_name,
    spend,
    revenue,
    growth_rate,
    config: DomainConfig,
    access_key=None,
    secret_key=None,
    bedrock_api_key=None,
):
    prompt = f"""
Business Unit: {unit_name}
Current {config.spend_label}: ${spend:,.2f}
{config.revenue_label}: ${revenue:,.2f}
Quarterly Growth: {growth_rate:.2f}%

Task: Provide a 2-sentence executive briefing.
Focus on whether this spend profile is a healthy investment or an efficiency risk.
"""
    return invoke_bedrock(prompt, config, access_key, secret_key, bedrock_api_key)


def build_forecast_prompt(cost_df, sales_df, label: str, month_list: str, config: DomainConfig):
    prompt = (
        f"Based on the following data, provide a forecast for the next {config.forecast_horizon_months} months "
        f"({month_list}). Return only the forecast content and do not include a title or heading. "
        "Write in plain text paragraphs with normal sentence spacing. Do not use markdown, italics, bullet points, "
        "tables, or line breaks between individual letters or words.\n"
    )
    if cost_df is not None:
        prompt += f"Cost Data: {cost_df.to_string()}\n"
    if sales_df is not None:
        prompt += f"Business Data: {sales_df.to_string()}\n"
    return prompt