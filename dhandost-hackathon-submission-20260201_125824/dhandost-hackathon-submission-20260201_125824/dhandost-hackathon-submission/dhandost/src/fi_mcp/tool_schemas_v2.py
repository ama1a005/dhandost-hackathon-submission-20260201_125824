"""
Fi Money MCP Tool Schemas v2 - With Passcode Authentication
Updated to support Fi Money's passcode authentication flow
"""

FI_MONEY_TOOL_SCHEMAS_V2 = [
    {
        "name": "fi_get_net_worth",
        "description": "Retrieves consolidated net worth from Fi Money including all assets (bank accounts, mutual funds, stocks, EPF, gold, real estate) and liabilities (loans, credit cards). Provides a complete financial snapshot. Requires passcode authentication on first use.",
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
                },
                "phone_number": {
                    "type": "string",
                    "description": "Fi-registered phone number (e.g., +919876543210). Required only for authentication."
                },
                "passcode": {
                    "type": "string",
                    "description": "6-digit passcode from Fi Money app (Net Worth → Talk to AI → Get Passcode). Required only for authentication."
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fi_analyze_portfolio",
        "description": "Provides AI-powered portfolio analysis using Fi Money data. Returns portfolio score, risk profile, asset allocation analysis, diversification metrics, and personalized insights. Requires passcode authentication on first use.",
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
                },
                "phone_number": {
                    "type": "string",
                    "description": "Fi-registered phone number. Required only for authentication."
                },
                "passcode": {
                    "type": "string",
                    "description": "6-digit passcode from Fi Money app. Required only for authentication."
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fi_project_financial_goal",
        "description": "Projects timeline and feasibility to achieve financial goals based on current assets, savings rate, and expected returns. Provides milestone tracking and recommendations. Requires passcode authentication on first use.",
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
                },
                "phone_number": {
                    "type": "string",
                    "description": "Fi-registered phone number. Required only for authentication."
                },
                "passcode": {
                    "type": "string",
                    "description": "6-digit passcode from Fi Money app. Required only for authentication."
                }
            },
            "required": ["user_id", "goal_name", "target_amount", "years"]
        }
    },
    {
        "name": "fi_get_transaction_history",
        "description": "Gets transaction history from Fi Money across all linked bank accounts, credit cards, and wallets. Includes category breakdown and spending summary. Requires passcode authentication on first use.",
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
                },
                "phone_number": {
                    "type": "string",
                    "description": "Fi-registered phone number. Required only for authentication."
                },
                "passcode": {
                    "type": "string",
                    "description": "6-digit passcode from Fi Money app. Required only for authentication."
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fi_identify_portfolio_mistakes",
        "description": "Identifies common portfolio mistakes such as over-diversification, insufficient emergency fund, tax inefficiency, and provides actionable recommendations with priority. Requires passcode authentication on first use.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation"
                },
                "phone_number": {
                    "type": "string",
                    "description": "Fi-registered phone number. Required only for authentication."
                },
                "passcode": {
                    "type": "string",
                    "description": "6-digit passcode from Fi Money app. Required only for authentication."
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fi_get_asset_allocation",
        "description": "Gets current asset allocation breakdown across equity, debt, gold, and cash with detailed sub-categories. Includes rebalancing suggestions and risk metrics. Requires passcode authentication on first use.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation"
                },
                "phone_number": {
                    "type": "string",
                    "description": "Fi-registered phone number. Required only for authentication."
                },
                "passcode": {
                    "type": "string",
                    "description": "6-digit passcode from Fi Money app. Required only for authentication."
                }
            },
            "required": ["user_id"]
        }
    }
]

# Tool names for easy reference
FI_MONEY_TOOL_NAMES_V2 = [schema["name"] for schema in FI_MONEY_TOOL_SCHEMAS_V2]

if __name__ == "__main__":
    import json
    print(json.dumps(FI_MONEY_TOOL_SCHEMAS_V2, indent=2))
