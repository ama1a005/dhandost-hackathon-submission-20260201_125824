"""
Model Configuration for Dhandost Financial Assistant
"""

import os
from strands.models import BedrockModel

# Model options - Claude Sonnet 4.5 is excellent for financial analysis
# Can be overridden via environment variable
DEFAULT_MODEL_ID = "global.anthropic.claude-sonnet-4-5-20250929-v1:0"
MODEL_ID = os.getenv("BEDROCK_MODEL_ID", DEFAULT_MODEL_ID)

# Alternative models for different use cases:
# - "anthropic.claude-3-5-sonnet-20241022-v2:0"  # Claude 3.5 Sonnet v2
# - "anthropic.claude-3-haiku-20240307-v1:0"    # Fast, cost-effective
# - "amazon.nova-pro-v1:0"                      # Amazon Nova Pro


def load_model() -> BedrockModel:
    """
    Get Bedrock model client for the Financial Assistant.
    Uses IAM authentication via the execution role.
    
    The model is configured with parameters optimized for:
    - Financial analysis accuracy
    - Structured data interpretation
    - Clear, actionable recommendations
    """
    return BedrockModel(
        model_id=MODEL_ID,
        # Inference parameters can be customized here if needed
        # temperature=0.7,  # Balanced creativity and accuracy
        # max_tokens=4096,  # Sufficient for detailed financial reports
    )


def get_model_info() -> dict:
    """Return information about the configured model."""
    return {
        "model_id": MODEL_ID,
        "provider": "bedrock",
        "description": "Claude Sonnet 4.5 - Optimized for financial analysis and recommendations"
    }
