# Cloud CFO Dashboard

A Streamlit application that ingests AWS cost data via CSV files for multiple business units, company sales or revenue data via CSV, and uses AWS Bedrock for forecasting and conversational predictive analytics.

## Modular Architecture

The application is split into reusable modules so the business domain can be changed without rewriting the Streamlit app:

- [app.py](app.py): thin entrypoint that wires the modules together.
- [executive_finops/config.py](executive_finops/config.py): domain configuration, labels, required columns, Bedrock model, and upload definitions.
- [executive_finops/data.py](executive_finops/data.py): CSV validation and dataset loading.
- [executive_finops/analytics.py](executive_finops/analytics.py): cloud efficiency metrics, growth calculations, and forecast window logic.
- [executive_finops/bedrock.py](executive_finops/bedrock.py): Bedrock invocation and prompt builders.
- [executive_finops/ui.py](executive_finops/ui.py): reusable Streamlit components and charts.

This separation lets you reuse the same code for cloud cost, business analytics, and forecasting in other domains such as retail, telecom, healthcare, manufacturing, or SaaS.

## Reusing For Another Domain

To adapt the app for another business domain, create a new `DomainConfig` in [executive_finops/config.py](executive_finops/config.py) and swap `CONFIG = DEFAULT_DOMAIN_CONFIG` in [app.py](app.py).

Example:

```python
from executive_finops.config import DomainConfig

RETAIL_CONFIG = DomainConfig(
	app_title="Retail Cloud Profitability Dashboard",
	unit_label="Business Segment",
	unit_column="Segment",
	spend_label="Cloud Spend",
	spend_column="Cloud_Spend",
	revenue_label="Gross Sales",
	revenue_column="Gross_Sales",
	volume_label="Orders",
	volume_column="Orders",
	cost_upload_labels=(
		"Ecommerce Segment Cost CSV",
		"Store Operations Cost CSV",
		"Supply Chain Cost CSV",
	),
	executive_persona="Strategic Retail CFO",
	executive_focus="gross margin, digital efficiency, and demand scaling",
)
```

The rest of the app will continue to work as long as your uploaded CSV files use the configured column names.

# Generated architecture diagram using mermaid tool
<img width="8192" height="6259" alt="Data-Driven Executive-2026-03-16-170524" src="https://github.com/user-attachments/assets/a8775a8f-3e35-43c3-8c59-8049e981bf7d" />


## Prerequisites

1. Python 3.8+
2. AWS account with Bedrock access (credentials entered in the app UI)

## Setup Instructions

### Step 1: Clone or Create the Project
- Create a new directory for the project
- Copy the provided files: `app.py`, `requirements.txt`

### Step 2: Set Up Python Environment
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### Step 3: Prepare CSV Files

Prepare three CSV files containing AWS cost data—one for each Line of Business (Consumer Banking, Investment Banking, Credit Card Services). Each should include at least `Month`, `Service`, and `AWS_Spend` columns.

The UI will allow you to upload these files directly; no external AWS configuration is required for costs.

For AI features (forecasting and conversational analytics), enter your AWS Access Key ID and Secret Access Key in the app's sidebar. Your AWS account must have Bedrock enabled and access to Titan models.

The UI will allow you to upload these files directly; no AWS CLI configuration is required for costs.

Ensure your default AWS credentials are configured (e.g., via `aws configure`) with permission to invoke Bedrock models.

### Step 4: Run the Application
```bash
streamlit run app.py
```

## Features

1. **Cost Data Upload**: Upload separate CSV files containing AWS cost data for each Line of Business
2. **CSV Data Upload**: Upload sales/revenue data in CSV format
3. **Data Visualization**: Interactive charts for costs (by service and LoB) and revenue
4. **LLM-Powered Forecasting**: Generate forecasts using AWS Bedrock
5. **Conversational Analytics**: Ask questions about your data in natural language

## Core Analytics And AI Functions

### Analytics In [executive_finops/analytics.py](executive_finops/analytics.py)

- `compute_growth_rate(values)` calculates period-over-period growth from the two most recent values in a sequence. It is used to convert raw business performance history into a percentage growth signal that can be passed into executive summaries.
- `build_unit_metrics(cost_df, sales_df, config)` prepares one briefing input record per configured business unit. It aligns cost and revenue data by unit, sorts each unit chronologically, pulls the most recent spend and revenue values, and adds a growth rate so downstream AI prompts have current business context.
- `compute_cloud_efficiency(cost_df, sales_df, config)` merges cost and business data into a single working dataset used by the dashboard. It derives `Cost_Per_Transaction` and `Cloud_Margin_Impact`, which are the main efficiency metrics shown in tables, charts, and executive summaries.
- `calculate_margin_alerts(df, config)` flags operating conditions where spend is increasing faster than revenue. It computes period-over-period AWS spend growth and revenue growth for each LoB, then labels each row as either `Margin Erosion` or `Healthy Scaling`.
- `build_forecast_window(cost_df, sales_df, months)` derives the next forecast period from the latest month found in the uploaded data. It returns both a compact display label and a human-readable month list so the UI title and Bedrock prompt stay aligned.
- `summarize_latest_period(master_df, config)` produces the executive KPI summary for the latest available month. It identifies the most recent reporting period, calculates average margin impact and cost per transaction, compares margin performance to the prior month, and determines the top growth LoB for the Executive Strategy Portal.

### Bedrock Integration In [executive_finops/bedrock.py](executive_finops/bedrock.py)

- `invoke_bedrock(prompt, config, access_key, secret_key, bedrock_api_key)` is the low-level AWS call. It builds the Bedrock runtime client with the configured region and model, submits the prompt payload, and returns the model text response or a user-readable error message if invocation fails.
- `ask_executive_ai(query, data_context, config, access_key, secret_key, bedrock_api_key)` builds the conversational executive-analysis prompt. It combines the user question, uploaded data context, and domain-specific executive persona so the answer stays focused on business outcomes rather than low-level infrastructure details.
- `get_executive_briefing(unit_name, spend, revenue, growth_rate, config, access_key, secret_key, bedrock_api_key)` generates short business-unit summaries for the briefing section. It passes each LoB's latest metrics into Bedrock and requests a concise assessment of whether the current spend profile looks efficient or risky.
- `build_forecast_prompt(cost_df, sales_df, label, month_list, config)` assembles the forecasting prompt from uploaded data. It includes the requested forecast horizon, the month range, and the uploaded cost and business tables so Bedrock can generate forward-looking narrative output using the same data visible in the dashboard.

## Usage

1. Enter your AWS Access Key ID and Secret Access Key in the sidebar for AI features
2. Upload up to three cost CSV files in the sidebar. The exact labels are controlled by the active domain configuration.
3. Upload a CSV file with sales or revenue data using the configured column names
4. Click "Load Data" to read and display the datasets
5. View data tables and visualizations
6. Use "Generate Forecast" for AI-powered predictions
7. Ask questions in the conversational interface

## Security Notes

- Ensure AWS credentials are properly secured
- Use IAM roles with minimal required permissions
- For production, consider using AWS Cognito or similar for authentication

## Troubleshooting

- If Bedrock calls fail, verify your AWS credentials entered in the sidebar and ensure Bedrock access is enabled in your AWS account
- CSV files should have proper headers (e.g. Month, Service, AWS_Spend for cost data; Month, Revenue for sales data) for visualization
