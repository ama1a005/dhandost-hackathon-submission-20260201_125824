"""
Chart Generation Tools for DhanDost Financial Assistant
Enables the agent to create beautiful visualizations for financial data
"""

import json
from typing import List, Dict, Any, Optional
from strands import tool


@tool
def create_line_chart(
    data: List[Dict[str, Any]],
    x_key: str,
    y_keys: List[str],
    title: Optional[str] = None
) -> str:
    """
    Create a line chart for time-series or trend data.
    
    Args:
        data: List of data points, e.g. [{"month": "Jan", "income": 5000, "expenses": 3000}, ...]
        x_key: Key for X-axis (e.g., "month", "date", "week")
        y_keys: List of keys for Y-axis lines (e.g., ["income", "expenses"])
        title: Optional chart title
    
    Returns:
        Markdown code block with chart data that frontend will render
    
    Example:
        create_line_chart(
            data=[
                {"month": "Jan", "income": 5000, "expenses": 3000},
                {"month": "Feb", "income": 5500, "expenses": 3200}
            ],
            x_key="month",
            y_keys=["income", "expenses"],
            title="Income vs Expenses"
        )
    """
    chart_data = {
        "type": "line",
        "data": data,
        "xKey": x_key,
        "yKeys": y_keys,
        "title": title
    }
    
    # Return as markdown code block with 'chart' language
    return f"```chart\n{json.dumps(chart_data, indent=2)}\n```"


@tool
def create_bar_chart(
    data: List[Dict[str, Any]],
    x_key: str,
    y_keys: List[str],
    title: Optional[str] = None
) -> str:
    """
    Create a bar chart for comparing values across categories.
    
    Args:
        data: List of data points, e.g. [{"category": "Food", "amount": 500}, ...]
        x_key: Key for X-axis categories
        y_keys: List of keys for bar values
        title: Optional chart title
    
    Returns:
        Markdown code block with chart data that frontend will render
    
    Example:
        create_bar_chart(
            data=[
                {"category": "Food", "amount": 500},
                {"category": "Transport", "amount": 300},
                {"category": "Entertainment", "amount": 200}
            ],
            x_key="category",
            y_keys=["amount"],
            title="Spending by Category"
        )
    """
    chart_data = {
        "type": "bar",
        "data": data,
        "xKey": x_key,
        "yKeys": y_keys,
        "title": title
    }
    
    return f"```chart\n{json.dumps(chart_data, indent=2)}\n```"


@tool
def create_pie_chart(
    data: List[Dict[str, Any]],
    name_key: str,
    value_key: str,
    title: Optional[str] = None
) -> str:
    """
    Create a pie chart for showing proportions/percentages.
    
    Args:
        data: List of data points, e.g. [{"category": "Food", "amount": 500}, ...]
        name_key: Key for slice names/labels
        value_key: Key for slice values
        title: Optional chart title
    
    Returns:
        Markdown code block with chart data that frontend will render
    
    Example:
        create_pie_chart(
            data=[
                {"category": "Food", "amount": 500},
                {"category": "Transport", "amount": 300},
                {"category": "Entertainment", "amount": 200}
            ],
            name_key="category",
            value_key="amount",
            title="Budget Allocation"
        )
    """
    chart_data = {
        "type": "pie",
        "data": data,
        "nameKey": name_key,
        "valueKey": value_key,
        "title": title
    }
    
    return f"```chart\n{json.dumps(chart_data, indent=2)}\n```"


@tool
def create_area_chart(
    data: List[Dict[str, Any]],
    x_key: str,
    y_keys: List[str],
    title: Optional[str] = None
) -> str:
    """
    Create an area chart for showing cumulative or stacked data over time.
    
    Args:
        data: List of data points
        x_key: Key for X-axis
        y_keys: List of keys for area values
        title: Optional chart title
    
    Returns:
        Markdown code block with chart data that frontend will render
    
    Example:
        create_area_chart(
            data=[
                {"month": "Jan", "savings": 2000, "investments": 1000},
                {"month": "Feb", "savings": 2500, "investments": 1500}
            ],
            x_key="month",
            y_keys=["savings", "investments"],
            title="Wealth Growth"
        )
    """
    chart_data = {
        "type": "area",
        "data": data,
        "xKey": x_key,
        "yKeys": y_keys,
        "title": title
    }
    
    return f"```chart\n{json.dumps(chart_data, indent=2)}\n```"


# Helper function to format financial data for charts
def format_transaction_data_for_chart(transactions: List[Dict], group_by: str = "category") -> List[Dict]:
    """
    Helper to transform transaction data into chart-friendly format.
    
    Args:
        transactions: List of transaction dictionaries
        group_by: How to group data ("category", "date", "month")
    
    Returns:
        Formatted data ready for charting
    """
    if group_by == "category":
        # Group by category and sum amounts
        category_totals = {}
        for txn in transactions:
            category = txn.get("category", "Other")
            amount = abs(txn.get("amount", 0))
            category_totals[category] = category_totals.get(category, 0) + amount
        
        return [{"category": cat, "amount": amt} for cat, amt in category_totals.items()]
    
    elif group_by == "month":
        # Group by month
        from datetime import datetime
        month_totals = {}
        for txn in transactions:
            date_str = txn.get("date", "")
            try:
                date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                month = date.strftime("%b %Y")
                amount = abs(txn.get("amount", 0))
                month_totals[month] = month_totals.get(month, 0) + amount
            except:
                continue
        
        return [{"month": month, "amount": amt} for month, amt in month_totals.items()]
    
    return []
