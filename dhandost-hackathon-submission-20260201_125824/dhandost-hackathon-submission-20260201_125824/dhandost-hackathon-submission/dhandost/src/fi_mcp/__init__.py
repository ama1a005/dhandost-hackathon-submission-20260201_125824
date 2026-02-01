"""
Fi Money MCP Server Module
Provides access to Fi Money consolidated financial data via MCP protocol.

Tools:
- get_net_worth: Retrieves consolidated net worth from Fi Money
- analyze_portfolio: Provides AI-powered portfolio analysis
- project_financial_goal: Projects timeline to achieve financial goals
- get_transaction_history: Gets transaction history from Fi
- identify_portfolio_mistakes: Identifies common portfolio mistakes
- get_asset_allocation: Gets current asset allocation breakdown
"""

from .server import (
    get_net_worth,
    analyze_portfolio,
    project_financial_goal,
    get_transaction_history,
    identify_portfolio_mistakes,
    get_asset_allocation,
)

__all__ = [
    "get_net_worth",
    "analyze_portfolio", 
    "project_financial_goal",
    "get_transaction_history",
    "identify_portfolio_mistakes",
    "get_asset_allocation",
]
