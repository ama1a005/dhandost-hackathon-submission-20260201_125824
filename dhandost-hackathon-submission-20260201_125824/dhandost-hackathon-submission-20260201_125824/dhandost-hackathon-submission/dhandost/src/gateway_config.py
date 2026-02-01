"""
AgentCore Gateway Configuration for Dhandost Financial Assistant
Multi-tenant authentication using Cognito User Pool

Includes:
- Financial Tools Gateway (transaction_manager, budget_manager, etc.)
- Fi Money MCP Server (net_worth, portfolio_analysis, goal_projection, etc.)
"""

import os

# Gateway Configuration
# This gateway hosts multiple MCP targets:
# 1. financial-tools: Core DhanDost transaction/budget management
# 2. fi-money-tools: Fi Money consolidated financial data
GATEWAY_CONFIG = {
    "id": "dhandost-financial-gateway-b4spevzzvj",
    "arn": "arn:aws:bedrock-agentcore:us-west-2:508591324954:gateway/dhandost-financial-gateway-b4spevzzvj",
    "mcp_url": "https://dhandost-financial-gateway-b4spevzzvj.gateway.bedrock-agentcore.us-west-2.amazonaws.com/mcp",
    "region": "us-west-2"
}

# Fi Money MCP Configuration
FI_MONEY_CONFIG = {
    "enabled": True,
    "target_name": "fi-money-tools",
    "api_endpoint": os.getenv("FI_API_ENDPOINT", "https://api.fi.money/mcp"),
    "tools": [
        "fi_get_net_worth",
        "fi_analyze_portfolio",
        "fi_project_financial_goal",
        "fi_get_transaction_history",
        "fi_identify_portfolio_mistakes",
        "fi_get_asset_allocation"
    ]
}

# Market Research MCP Configuration
MARKET_RESEARCH_CONFIG = {
    "enabled": True,
    "target_name": "market-research-tools",
    "tools": [
        "get_stock_quote",
        "get_market_news",
        "research_stock",
        "predict_market_trends",
        "get_portfolio_recommendations",
        "compare_stocks"
    ],
    "api_keys": {
        "perplexity": os.getenv("PERPLEXITY_API_KEY"),
        "finnhub": os.getenv("FINNHUB_API_KEY")
    }
}

# User Authentication Pool Configuration
# This is the Cognito pool where end-users authenticate
USER_AUTH_CONFIG = {
    "user_pool_id": "us-west-2_acI2xr8cK",
    "client_id": "367ebq4erlfbm4romctdblrfnv",
    # No client secret - public client for SPA
    "client_secret": None,
    "region": "us-west-2"
}

# Deprecated: M2M OAuth Configuration (kept for backward compatibility)
# The Gateway now uses user tokens for authentication
OAUTH_CONFIG = {
    "user_pool_id": os.getenv("AGENTCORE_GATEWAY_USER_POOL_ID", None),
    "client_id": os.getenv("AGENTCORE_GATEWAY_CLIENT_ID", None),
    "client_secret": os.getenv("AGENTCORE_GATEWAY_CLIENT_SECRET", None),
    "token_url": os.getenv("AGENTCORE_GATEWAY_TOKEN_URL", "https://agentcore-30ad8df5.auth.us-west-2.amazoncognito.com/oauth2/token"),
    "scope": os.getenv("AGENTCORE_GATEWAY_SCOPE", "dhandost-financial-gateway/invoke")
}


def get_gateway_url():
    """Get the gateway MCP URL, with environment variable override."""
    return os.getenv("AGENTCORE_GATEWAY_MCP_URL", GATEWAY_CONFIG["mcp_url"])


def get_user_auth_config():
    """Get user authentication pool configuration."""
    return {
        "user_pool_id": os.getenv("COGNITO_USER_POOL_ID", USER_AUTH_CONFIG["user_pool_id"]),
        "client_id": os.getenv("COGNITO_CLIENT_ID", USER_AUTH_CONFIG["client_id"]),
        "region": os.getenv("AWS_REGION", USER_AUTH_CONFIG["region"])
    }


def get_oauth_config():
    """Get OAuth configuration with environment variable overrides."""
    return {
        "client_id": os.getenv("AGENTCORE_GATEWAY_CLIENT_ID", OAUTH_CONFIG["client_id"]),
        "client_secret": os.getenv("AGENTCORE_GATEWAY_CLIENT_SECRET", OAUTH_CONFIG["client_secret"]),
        "token_url": os.getenv("AGENTCORE_GATEWAY_TOKEN_URL", OAUTH_CONFIG["token_url"]),
        "scope": os.getenv("AGENTCORE_GATEWAY_SCOPE", OAUTH_CONFIG["scope"])
    }


def get_fi_money_config():
    """Get Fi Money MCP configuration."""
    return {
        "enabled": os.getenv("FI_MONEY_ENABLED", "true").lower() == "true",
        "target_name": FI_MONEY_CONFIG["target_name"],
        "api_endpoint": FI_MONEY_CONFIG["api_endpoint"],
        "tools": FI_MONEY_CONFIG["tools"]
    }


def is_fi_money_enabled():
    """Check if Fi Money integration is enabled."""
    return get_fi_money_config()["enabled"]


def get_market_research_config():
    """Get Market Research configuration."""
    return {
        "enabled": os.getenv("MARKET_RESEARCH_ENABLED", "true").lower() == "true",
        "target_name": MARKET_RESEARCH_CONFIG["target_name"],
        "tools": MARKET_RESEARCH_CONFIG["tools"],
        "api_keys": {
            "perplexity": os.getenv("PERPLEXITY_API_KEY", MARKET_RESEARCH_CONFIG["api_keys"]["perplexity"]),
            "finnhub": os.getenv("FINNHUB_API_KEY", MARKET_RESEARCH_CONFIG["api_keys"]["finnhub"])
        }
    }


def is_market_research_enabled():
    """Check if Market Research integration is enabled."""
    return get_market_research_config()["enabled"]
