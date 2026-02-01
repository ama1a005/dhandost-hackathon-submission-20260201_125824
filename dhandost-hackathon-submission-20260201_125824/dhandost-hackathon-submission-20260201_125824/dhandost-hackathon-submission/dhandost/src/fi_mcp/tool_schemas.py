"""
Fi Money MCP Tool Schemas for AgentCore Gateway Integration
These schemas define the tools exposed via the MCP protocol.
"""

FI_MONEY_TOOL_SCHEMAS = [
    {
        "name": "fi_get_net_worth",
        "description": "Retrieves consolidated net worth from Fi Money including all assets (bank accounts, mutual funds, stocks, EPF, gold, real estate) and liabilities (loans, credit cards). Provides a complete financial snapshot. Authentication handled automatically via OAuth.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation"
                },
                "include_breakdown": {
                    "type": "boolean",
                    "description": "Whether to include detailed breakdown of assets and liabilities (defaults to true if not specified)"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fi_analyze_portfolio",
        "description": "Provides AI-powered portfolio analysis using Fi Money data. Returns portfolio score, risk profile, asset allocation analysis, diversification metrics, and personalized insights. Authentication handled automatically via OAuth.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation"
                },
                "detailed": {
                    "type": "boolean",
                    "description": "Whether to include detailed analysis with insights and recommendations (defaults to true if not specified)"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fi_project_financial_goal",
        "description": "Projects timeline and feasibility to achieve financial goals based on current assets, savings rate, and expected returns. Provides milestone tracking and recommendations. Authentication handled automatically via OAuth.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation"
                },
                "goal_name": {
                    "type": "string",
                    "description": "Name of the financial goal (e.g., 'House Down Payment', 'Retirement', 'Child Education', 'Career Break')"
                },
                "target_amount": {
                    "type": "number",
                    "description": "Target amount to achieve in INR"
                },
                "years": {
                    "type": "integer",
                    "description": "Number of years to achieve the goal (between 1 and 50)"
                }
            },
            "required": ["user_id", "goal_name", "target_amount", "years"]
        }
    },
    {
        "name": "fi_get_transaction_history",
        "description": "Gets transaction history from Fi Money across all linked bank accounts, credit cards, and wallets. Includes category breakdown and spending summary. Authentication handled automatically via OAuth.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation"
                },
                "days": {
                    "type": "integer",
                    "description": "Number of days of history to retrieve (defaults to 30, range: 1-365)"
                },
                "category": {
                    "type": "string",
                    "description": "Optional category filter (e.g., 'Food & Dining', 'Shopping', 'Transport')"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fi_identify_portfolio_mistakes",
        "description": "Identifies common portfolio mistakes such as over-diversification, insufficient emergency fund, tax inefficiency, and provides actionable recommendations with priority. Authentication handled automatically via OAuth.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fi_get_asset_allocation",
        "description": "Gets current asset allocation breakdown across equity, debt, gold, and cash with detailed sub-categories. Includes rebalancing suggestions and risk metrics. Authentication handled automatically via OAuth.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation"
                }
            },
            "required": ["user_id"]
        }
    }
]

# Tool names for easy reference
FI_MONEY_TOOL_NAMES = [schema["name"] for schema in FI_MONEY_TOOL_SCHEMAS]

if __name__ == "__main__":
    import json
    print(json.dumps(FI_MONEY_TOOL_SCHEMAS, indent=2))
