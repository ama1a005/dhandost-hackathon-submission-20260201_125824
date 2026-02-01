"""
Fi Money MCP Server Implementation
Connects to Fi Money API for consolidated financial data access.

Fi Money provides access to:
- Bank accounts
- Mutual funds and investment apps
- Loans and credit cards
- Insurance policies
- EPF, real estate, gold, stocks

This module implements the MCP tools that interface with Fi Money's data.
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from decimal import Decimal

logger = logging.getLogger(__name__)

# Fi Money API Configuration
FI_API_ENDPOINT = os.getenv("FI_API_ENDPOINT", "https://api.fi.money/mcp")
FI_MCP_PASSCODE = os.getenv("FI_MCP_PASSCODE")  # Set via environment or at runtime


class FiMoneyClient:
    """Client for interacting with Fi Money API."""
    
    def __init__(self, passcode: Optional[str] = None):
        self.passcode = passcode or FI_MCP_PASSCODE
        self.api_endpoint = FI_API_ENDPOINT
        self._session = None
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make authenticated request to Fi Money API."""
        import requests
        
        if not self.passcode:
            raise ValueError("Fi Money passcode not configured. Generate one from Fi app.")
        
        headers = {
            "Authorization": f"Bearer {self.passcode}",
            "Content-Type": "application/json",
            "X-Fi-Client": "dhandost-agent"
        }
        
        try:
            response = requests.get(
                f"{self.api_endpoint}/{endpoint}",
                headers=headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Fi Money API request failed: {e}")
            raise


# Simulated Fi Money data for development/demo
# In production, this would call the actual Fi Money API
class FiMoneySimulator:
    """Simulates Fi Money data for development and testing."""
    
    @staticmethod
    def get_net_worth_data(user_id: str) -> Dict:
        """Generate simulated net worth data."""
        return {
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "currency": "INR",
            "total_assets": 2547832.50,
            "total_liabilities": 425000.00,
            "net_worth": 2122832.50,
            "assets": {
                "bank_accounts": {
                    "total": 385000.00,
                    "accounts": [
                        {"name": "Fi Savings", "balance": 285000.00, "type": "savings"},
                        {"name": "HDFC Salary", "balance": 100000.00, "type": "salary"}
                    ]
                },
                "mutual_funds": {
                    "total": 875432.50,
                    "invested": 750000.00,
                    "returns": 125432.50,
                    "returns_percent": 16.72,
                    "holdings": [
                        {"name": "Parag Parikh Flexi Cap", "value": 325000.00, "returns_percent": 18.5},
                        {"name": "PPFAS Aggressive Hybrid", "value": 275432.50, "returns_percent": 15.2},
                        {"name": "Nifty 50 Index Fund", "value": 275000.00, "returns_percent": 14.8}
                    ]
                },
                "stocks": {
                    "total": 425000.00,
                    "invested": 380000.00,
                    "returns": 45000.00,
                    "returns_percent": 11.84
                },
                "epf": {
                    "total": 562400.00,
                    "employer_contribution": 281200.00,
                    "employee_contribution": 281200.00
                },
                "gold": {
                    "total": 200000.00,
                    "digital_gold_grams": 25.5,
                    "price_per_gram": 7843.00
                },
                "fixed_deposits": {
                    "total": 100000.00,
                    "accounts": [
                        {"bank": "SBI", "amount": 100000.00, "rate": 6.5, "maturity_date": "2025-06-15"}
                    ]
                }
            },
            "liabilities": {
                "credit_cards": {
                    "total": 25000.00,
                    "cards": [
                        {"name": "HDFC Regalia", "outstanding": 25000.00, "limit": 300000.00}
                    ]
                },
                "loans": {
                    "total": 400000.00,
                    "active_loans": [
                        {"type": "personal_loan", "bank": "ICICI", "outstanding": 400000.00, "emi": 15000.00}
                    ]
                }
            },
            "month_over_month_change": {
                "amount": 45230.00,
                "percent": 2.18
            }
        }
    
    @staticmethod
    def get_portfolio_analysis(user_id: str) -> Dict:
        """Generate portfolio analysis."""
        return {
            "user_id": user_id,
            "analysis_date": datetime.utcnow().isoformat(),
            "portfolio_score": 72,
            "risk_profile": "Moderate",
            "asset_allocation": {
                "equity": {"percent": 51.0, "amount": 1300432.50, "target": 50},
                "debt": {"percent": 27.5, "amount": 700000.00, "target": 30},
                "gold": {"percent": 7.8, "amount": 200000.00, "target": 10},
                "cash": {"percent": 13.7, "amount": 347400.00, "target": 10}
            },
            "diversification_score": 68,
            "risk_metrics": {
                "portfolio_volatility": "Medium",
                "concentration_risk": "Low",
                "liquidity_ratio": 0.85
            },
            "insights": [
                {
                    "type": "opportunity",
                    "message": "Your cash allocation is high. Consider deploying to liquid funds for better returns.",
                    "impact": "Could improve returns by 2-3% annually"
                },
                {
                    "type": "warning",
                    "message": "Gold allocation below target. Consider adding for inflation hedge.",
                    "impact": "Current: 7.8%, Target: 10%"
                },
                {
                    "type": "positive",
                    "message": "Equity allocation is well-balanced with good diversification across market caps.",
                    "impact": "Portfolio beta: 0.95"
                }
            ],
            "performance": {
                "1_month": {"percent": 2.18, "amount": 45230.00},
                "3_month": {"percent": 5.42, "amount": 109500.00},
                "6_month": {"percent": 8.75, "amount": 171000.00},
                "1_year": {"percent": 14.32, "amount": 266500.00},
                "since_inception": {"percent": 24.85, "amount": 421000.00}
            }
        }
    
    @staticmethod
    def project_goal(user_id: str, goal_name: str, target_amount: float, years: int) -> Dict:
        """Project financial goal achievement."""
        net_worth = FiMoneySimulator.get_net_worth_data(user_id)
        
        current_savings = net_worth["total_assets"]
        monthly_savings_rate = 45000  # Estimated from transaction patterns
        annual_return = 0.12  # Expected return
        
        # Calculate future value with monthly contributions
        months = years * 12
        future_value = current_savings
        for _ in range(months):
            future_value = future_value * (1 + annual_return/12) + monthly_savings_rate
        
        shortfall = max(0, target_amount - future_value)
        achievement_probability = min(100, (future_value / target_amount) * 100)
        
        # Calculate required monthly savings if there's a shortfall
        if shortfall > 0:
            # PMT formula simplified
            required_monthly = (target_amount - current_savings * (1 + annual_return) ** years) / (
                (((1 + annual_return/12) ** months - 1) / (annual_return/12))
            )
        else:
            required_monthly = monthly_savings_rate
        
        return {
            "user_id": user_id,
            "goal": {
                "name": goal_name,
                "target_amount": target_amount,
                "target_years": years,
                "target_date": (datetime.now() + timedelta(days=years*365)).strftime("%Y-%m-%d")
            },
            "current_state": {
                "total_assets": current_savings,
                "monthly_savings": monthly_savings_rate,
                "savings_rate_percent": 35
            },
            "projection": {
                "projected_value": round(future_value, 2),
                "shortfall": round(shortfall, 2),
                "surplus": round(max(0, future_value - target_amount), 2),
                "achievement_probability": round(achievement_probability, 1)
            },
            "recommendations": [
                {
                    "action": "increase_savings" if shortfall > 0 else "maintain_course",
                    "message": f"{'Increase monthly savings to ₹' + str(int(required_monthly)) if shortfall > 0 else 'You are on track! Continue current savings pattern.'}",
                    "impact": f"{'Would close the gap of ₹' + str(int(shortfall)) if shortfall > 0 else 'Projected surplus of ₹' + str(int(future_value - target_amount))}"
                },
                {
                    "action": "optimize_returns",
                    "message": "Consider increasing equity allocation for higher long-term returns",
                    "impact": "Could improve returns by 2-3% annually"
                }
            ],
            "milestones": [
                {"year": 1, "projected_value": round(current_savings * 1.12 + monthly_savings_rate * 12, 2)},
                {"year": years // 2, "projected_value": round(future_value * 0.45, 2)},
                {"year": years, "projected_value": round(future_value, 2)}
            ]
        }
    
    @staticmethod
    def get_transactions(user_id: str, days: int = 30, category: Optional[str] = None) -> Dict:
        """Get transaction history from Fi."""
        base_transactions = [
            {"date": "2026-01-20", "description": "Swiggy Order", "amount": -450, "category": "Food & Dining", "account": "Fi Savings"},
            {"date": "2026-01-19", "description": "Amazon Shopping", "amount": -2999, "category": "Shopping", "account": "HDFC Credit"},
            {"date": "2026-01-18", "description": "Netflix Subscription", "amount": -649, "category": "Entertainment", "account": "Fi Savings"},
            {"date": "2026-01-17", "description": "Salary Credit", "amount": 125000, "category": "Income", "account": "HDFC Salary"},
            {"date": "2026-01-16", "description": "Uber Ride", "amount": -345, "category": "Transport", "account": "Fi Savings"},
            {"date": "2026-01-15", "description": "Electricity Bill", "amount": -1850, "category": "Utilities", "account": "Fi Savings"},
            {"date": "2026-01-14", "description": "SIP - PPFAS Flexi Cap", "amount": -25000, "category": "Investment", "account": "Fi Savings"},
            {"date": "2026-01-13", "description": "Grocery - BigBasket", "amount": -3200, "category": "Groceries", "account": "Fi Savings"},
            {"date": "2026-01-12", "description": "Freelance Payment", "amount": 15000, "category": "Income", "account": "Fi Savings"},
            {"date": "2026-01-10", "description": "Rent Payment", "amount": -28000, "category": "Rent", "account": "Fi Savings"},
        ]
        
        if category:
            base_transactions = [t for t in base_transactions if t["category"].lower() == category.lower()]
        
        total_income = sum(t["amount"] for t in base_transactions if t["amount"] > 0)
        total_expenses = sum(t["amount"] for t in base_transactions if t["amount"] < 0)
        
        return {
            "user_id": user_id,
            "period": {
                "start": (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d"),
                "end": datetime.now().strftime("%Y-%m-%d"),
                "days": days
            },
            "summary": {
                "total_income": total_income,
                "total_expenses": abs(total_expenses),
                "net_flow": total_income + total_expenses,
                "transaction_count": len(base_transactions)
            },
            "transactions": base_transactions,
            "by_category": {
                "Food & Dining": -450,
                "Shopping": -2999,
                "Entertainment": -649,
                "Transport": -345,
                "Utilities": -1850,
                "Investment": -25000,
                "Groceries": -3200,
                "Rent": -28000,
                "Income": 140000
            }
        }
    
    @staticmethod
    def identify_mistakes(user_id: str) -> Dict:
        """Identify common portfolio mistakes."""
        return {
            "user_id": user_id,
            "analysis_date": datetime.utcnow().isoformat(),
            "mistakes_found": 3,
            "mistakes": [
                {
                    "severity": "high",
                    "category": "over_diversification",
                    "title": "Too Many Similar Funds",
                    "description": "You have 3 large-cap funds with overlapping holdings (>60% overlap). This creates redundancy without additional diversification benefit.",
                    "impact": "Paying higher expense ratios without meaningful diversification",
                    "recommendation": "Consider consolidating into 1-2 quality large-cap funds",
                    "potential_savings": "₹5,000-8,000 annually in expense ratios"
                },
                {
                    "severity": "medium",
                    "category": "emergency_fund",
                    "title": "Insufficient Emergency Fund",
                    "description": "Your liquid/savings allocation (₹3.85L) covers only 2.5 months of expenses. Recommended: 6 months.",
                    "impact": "Financial vulnerability during unexpected events",
                    "recommendation": "Build emergency fund to ₹9L before aggressive investing",
                    "potential_savings": "Avoiding high-interest debt during emergencies"
                },
                {
                    "severity": "low",
                    "category": "tax_optimization",
                    "title": "ELSS Opportunity Missed",
                    "description": "You have unused 80C limit. ELSS funds can provide tax savings + equity exposure.",
                    "impact": "Missing tax deduction of up to ₹46,800 (30% bracket)",
                    "recommendation": "Invest ₹1.5L in ELSS before financial year end",
                    "potential_savings": "₹46,800 in tax savings"
                }
            ],
            "portfolio_health": {
                "overall_score": 72,
                "areas": {
                    "diversification": 65,
                    "risk_management": 70,
                    "tax_efficiency": 60,
                    "cost_optimization": 75,
                    "goal_alignment": 80
                }
            },
            "action_items": [
                {"priority": 1, "action": "Consolidate overlapping large-cap funds", "deadline": "This month"},
                {"priority": 2, "action": "Build emergency fund to 6 months", "deadline": "Next 3 months"},
                {"priority": 3, "action": "Invest in ELSS before March 31", "deadline": "Before FY end"}
            ]
        }
    
    @staticmethod
    def get_asset_allocation(user_id: str) -> Dict:
        """Get detailed asset allocation breakdown."""
        return {
            "user_id": user_id,
            "as_of": datetime.utcnow().isoformat(),
            "total_portfolio": 2547832.50,
            "allocation": {
                "equity": {
                    "percent": 51.0,
                    "amount": 1300432.50,
                    "breakdown": {
                        "large_cap": {"percent": 20, "amount": 509566.50},
                        "mid_cap": {"percent": 15, "amount": 382174.88},
                        "small_cap": {"percent": 8, "amount": 203826.60},
                        "flexi_cap": {"percent": 8, "amount": 203864.52}
                    }
                },
                "debt": {
                    "percent": 27.5,
                    "amount": 700000.00,
                    "breakdown": {
                        "fixed_deposits": {"percent": 4, "amount": 100000.00},
                        "epf": {"percent": 22, "amount": 562400.00},
                        "debt_funds": {"percent": 1.5, "amount": 37600.00}
                    }
                },
                "gold": {
                    "percent": 7.8,
                    "amount": 200000.00,
                    "breakdown": {
                        "digital_gold": {"percent": 7.8, "amount": 200000.00}
                    }
                },
                "cash": {
                    "percent": 13.7,
                    "amount": 347400.00,
                    "breakdown": {
                        "savings_accounts": {"percent": 13.7, "amount": 347400.00}
                    }
                }
            },
            "rebalancing_suggestions": [
                {
                    "asset_class": "gold",
                    "current": 7.8,
                    "target": 10,
                    "action": "buy",
                    "amount": 54783.25
                },
                {
                    "asset_class": "cash",
                    "current": 13.7,
                    "target": 10,
                    "action": "deploy",
                    "amount": 92616.75
                }
            ],
            "risk_metrics": {
                "portfolio_beta": 0.95,
                "sharpe_ratio": 1.2,
                "max_drawdown": -12.5,
                "volatility": "Medium"
            }
        }


# Tool implementations
def get_net_worth(user_id: str, include_breakdown: bool = True) -> Dict[str, Any]:
    """
    Retrieves consolidated net worth from Fi Money including all assets and liabilities.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        include_breakdown: Whether to include detailed breakdown (default: True)
    
    Returns:
        Dictionary containing net worth summary and optional detailed breakdown
    """
    logger.info(f"Getting net worth for user: {user_id}")
    
    try:
        # In production, use FiMoneyClient to call actual API
        # For now, use simulator
        data = FiMoneySimulator.get_net_worth_data(user_id)
        
        if not include_breakdown:
            return {
                "user_id": user_id,
                "net_worth": data["net_worth"],
                "total_assets": data["total_assets"],
                "total_liabilities": data["total_liabilities"],
                "currency": data["currency"],
                "timestamp": data["timestamp"]
            }
        
        return data
        
    except Exception as e:
        logger.error(f"Error getting net worth: {e}")
        return {
            "error": str(e),
            "user_id": user_id,
            "message": "Failed to retrieve net worth data from Fi Money"
        }


def analyze_portfolio(user_id: str, detailed: bool = True) -> Dict[str, Any]:
    """
    Provides AI-powered portfolio analysis using Fi Money data.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        detailed: Whether to include detailed analysis (default: True)
    
    Returns:
        Dictionary containing portfolio analysis, risk metrics, and insights
    """
    logger.info(f"Analyzing portfolio for user: {user_id}")
    
    try:
        data = FiMoneySimulator.get_portfolio_analysis(user_id)
        
        if not detailed:
            return {
                "user_id": user_id,
                "portfolio_score": data["portfolio_score"],
                "risk_profile": data["risk_profile"],
                "key_insight": data["insights"][0]["message"] if data["insights"] else None
            }
        
        return data
        
    except Exception as e:
        logger.error(f"Error analyzing portfolio: {e}")
        return {
            "error": str(e),
            "user_id": user_id,
            "message": "Failed to analyze portfolio"
        }


def project_financial_goal(
    user_id: str,
    goal_name: str,
    target_amount: float,
    years: int
) -> Dict[str, Any]:
    """
    Projects timeline and feasibility to achieve financial goals.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        goal_name: Name of the financial goal (e.g., "House Down Payment", "Retirement")
        target_amount: Target amount to achieve
        years: Number of years to achieve the goal
    
    Returns:
        Dictionary containing goal projection, recommendations, and milestones
    """
    logger.info(f"Projecting goal '{goal_name}' for user: {user_id}")
    
    if target_amount <= 0:
        return {"error": "Target amount must be positive", "user_id": user_id}
    
    if years <= 0 or years > 50:
        return {"error": "Years must be between 1 and 50", "user_id": user_id}
    
    try:
        return FiMoneySimulator.project_goal(user_id, goal_name, target_amount, years)
    except Exception as e:
        logger.error(f"Error projecting goal: {e}")
        return {
            "error": str(e),
            "user_id": user_id,
            "message": "Failed to project financial goal"
        }


def get_transaction_history(
    user_id: str,
    days: int = 30,
    category: Optional[str] = None
) -> Dict[str, Any]:
    """
    Gets transaction history from Fi Money across all linked accounts.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        days: Number of days of history to retrieve (default: 30)
        category: Optional category filter
    
    Returns:
        Dictionary containing transactions, summary, and category breakdown
    """
    logger.info(f"Getting transactions for user: {user_id}, days: {days}")
    
    try:
        return FiMoneySimulator.get_transactions(user_id, days, category)
    except Exception as e:
        logger.error(f"Error getting transactions: {e}")
        return {
            "error": str(e),
            "user_id": user_id,
            "message": "Failed to retrieve transaction history"
        }


def identify_portfolio_mistakes(user_id: str) -> Dict[str, Any]:
    """
    Identifies common portfolio mistakes and provides actionable recommendations.
    
    Args:
        user_id: User identifier for multi-tenant isolation
    
    Returns:
        Dictionary containing identified mistakes, severity, and action items
    """
    logger.info(f"Identifying portfolio mistakes for user: {user_id}")
    
    try:
        return FiMoneySimulator.identify_mistakes(user_id)
    except Exception as e:
        logger.error(f"Error identifying mistakes: {e}")
        return {
            "error": str(e),
            "user_id": user_id,
            "message": "Failed to analyze portfolio for mistakes"
        }


def get_asset_allocation(user_id: str) -> Dict[str, Any]:
    """
    Gets current asset allocation breakdown with rebalancing suggestions.
    
    Args:
        user_id: User identifier for multi-tenant isolation
    
    Returns:
        Dictionary containing asset allocation, breakdown, and rebalancing suggestions
    """
    logger.info(f"Getting asset allocation for user: {user_id}")
    
    try:
        return FiMoneySimulator.get_asset_allocation(user_id)
    except Exception as e:
        logger.error(f"Error getting asset allocation: {e}")
        return {
            "error": str(e),
            "user_id": user_id,
            "message": "Failed to retrieve asset allocation"
        }


# Lambda handler for MCP Gateway integration
def lambda_handler(event: Dict, context: Any) -> Dict:
    """
    Lambda handler for Fi Money MCP tools.
    Called by AgentCore Gateway via MCP protocol.
    """
    logger.info(f"Fi Money Lambda invoked with event: {json.dumps(event)}")
    
    tool_name = event.get("name")
    params = event.get("arguments", {})
    
    # Map tool names to functions
    tools = {
        "fi_get_net_worth": get_net_worth,
        "fi_analyze_portfolio": analyze_portfolio,
        "fi_project_financial_goal": project_financial_goal,
        "fi_get_transaction_history": get_transaction_history,
        "fi_identify_portfolio_mistakes": identify_portfolio_mistakes,
        "fi_get_asset_allocation": get_asset_allocation,
    }
    
    if tool_name not in tools:
        return {
            "error": f"Unknown tool: {tool_name}",
            "available_tools": list(tools.keys())
        }
    
    try:
        result = tools[tool_name](**params)
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(result, indent=2, default=str)
                }
            ]
        }
    except Exception as e:
        logger.exception(f"Error executing tool {tool_name}")
        return {
            "error": str(e),
            "tool": tool_name
        }


if __name__ == "__main__":
    # Test the tools locally
    import logging
    logging.basicConfig(level=logging.DEBUG)
    
    user_id = "test-user-001"
    
    print("=" * 60)
    print("Testing Fi Money MCP Tools")
    print("=" * 60)
    
    print("\n1. Get Net Worth:")
    result = get_net_worth(user_id)
    print(json.dumps(result, indent=2))
    
    print("\n2. Analyze Portfolio:")
    result = analyze_portfolio(user_id)
    print(json.dumps(result, indent=2))
    
    print("\n3. Project Financial Goal:")
    result = project_financial_goal(user_id, "House Down Payment", 2000000, 3)
    print(json.dumps(result, indent=2))
    
    print("\n4. Identify Portfolio Mistakes:")
    result = identify_portfolio_mistakes(user_id)
    print(json.dumps(result, indent=2))
