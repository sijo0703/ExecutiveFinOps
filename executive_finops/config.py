from dataclasses import dataclass, field


@dataclass(frozen=True)
class DomainConfig:
    app_title: str
    unit_label: str
    unit_column: str
    spend_label: str
    spend_column: str
    revenue_label: str
    revenue_column: str
    volume_label: str
    volume_column: str
    cost_upload_labels: tuple[str, ...] = field(default_factory=tuple)
    executive_persona: str = "Strategic Cloud CFO"
    executive_focus: str = "ROI, margin erosion, and scaling efficiency"
    forecast_horizon_months: int = 3
    aws_region: str = "us-east-1"
    model_id: str = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"


DEFAULT_DOMAIN_CONFIG = DomainConfig(
    app_title="Cloud CFO Dashboard",
    unit_label="LoB",
    unit_column="LoB",
    spend_label="AWS Spend",
    spend_column="AWS_Spend",
    revenue_label="Revenue",
    revenue_column="Revenue",
    volume_label="Transactions",
    volume_column="Transactions",
    cost_upload_labels=(
        "Consumer Banking Cost CSV",
        "Investment Banking Cost CSV",
        "Credit Card Services Cost CSV",
    ),
)