"""
Tool schemas for Market Research MCP tools.
Defines the interface for each tool that will be exposed via the MCP Gateway.
"""

MARKET_RESEARCH_TOOLS = [
    {
        "name": "get_stock_quote",
        "description": "Get real-time stock quote and key metrics for a given symbol. Returns current price, change, volume, high/low, and other trading metrics.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation (required)"
                },
                "symbol": {
                    "type": "string",
                    "description": "Stock symbol/ticker (e.g., 'AAPL', 'TSLA', 'RELIANCE.NS')"
                }
            },
            "required": ["user_id", "symbol"]
        }
    },
    {
        "name": "get_market_news",
        "description": "Get latest market news and updates. Returns recent news articles with headlines, summaries, and sources. Useful for understanding current market sentiment and events.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation (required)"
                },
                "category": {
                    "type": "string",
                    "description": "News category: 'general', 'forex', 'crypto', 'merger'",
                    "enum": ["general", "forex", "crypto", "merger"],
                    "default": "general"
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of news items to return (default: 10)",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 10
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "research_stock",
        "description": "Perform comprehensive stock research and analysis. Returns detailed analysis including fundamentals, technicals, sentiment, growth prospects, risks, and investment recommendations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation (required)"
                },
                "symbol": {
                    "type": "string",
                    "description": "Stock symbol to research (e.g., 'AAPL', 'GOOGL')"
                },
                "analysis_type": {
                    "type": "string",
                    "description": "Type of analysis to perform",
                    "enum": ["comprehensive", "technical", "fundamental", "sentiment"],
                    "default": "comprehensive"
                }
            },
            "required": ["user_id", "symbol"]
        }
    },
    {
        "name": "predict_market_trends",
        "description": "Predict market trends and identify potential opportunities or risks. Returns analysis of likely market movements, stocks to watch, and key catalysts for the specified timeframe.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation (required)"
                },
                "timeframe": {
                    "type": "string",
                    "description": "Prediction timeframe",
                    "enum": ["1_week", "1_month", "3_months", "6_months"],
                    "default": "1_week"
                },
                "focus": {
                    "type": "string",
                    "description": "Focus area or sector",
                    "enum": ["general", "tech", "finance", "energy", "healthcare", "consumer"],
                    "default": "general"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "get_portfolio_recommendations",
        "description": "Get personalized stock recommendations based on user's portfolio and investment preferences. Considers existing holdings, risk tolerance, and investment goals to suggest complementary stocks.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation (required)"
                },
                "portfolio_context": {
                    "type": "object",
                    "description": "Optional current portfolio data from Fi Money (assets, allocation, holdings)",
                    "properties": {
                        "total_assets": {"type": "number"},
                        "equity_percent": {"type": "number"},
                        "holdings": {
                            "type": "array",
                            "items": {"type": "object"}
                        }
                    }
                },
                "investment_goal": {
                    "type": "string",
                    "description": "Investment goal",
                    "enum": ["growth", "income", "balanced", "aggressive"],
                    "default": "growth"
                },
                "risk_tolerance": {
                    "type": "string",
                    "description": "Risk tolerance level",
                    "enum": ["conservative", "moderate", "aggressive"],
                    "default": "moderate"
                }
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "compare_stocks",
        "description": "Compare multiple stocks across various metrics. Returns side-by-side comparison and recommendation on which stock offers better value or opportunity.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User identifier for multi-tenant isolation (required)"
                },
                "symbols": {
                    "type": "array",
                    "description": "List of stock symbols to compare (minimum 2)",
                    "items": {"type": "string"},
                    "minItems": 2,
                    "maxItems": 5
                },
                "comparison_type": {
                    "type": "string",
                    "description": "Type of comparison",
                    "enum": ["comprehensive", "valuation", "growth", "risk"],
                    "default": "comprehensive"
                }
            },
            "required": ["user_id", "symbols"]
        }
    }
]


def get_tool_schemas():
    """Return all market research tool schemas."""
    return MARKET_RESEARCH_TOOLS


def get_tool_names():
    """Return list of all tool names."""
    return [tool["name"] for tool in MARKET_RESEARCH_TOOLS]
