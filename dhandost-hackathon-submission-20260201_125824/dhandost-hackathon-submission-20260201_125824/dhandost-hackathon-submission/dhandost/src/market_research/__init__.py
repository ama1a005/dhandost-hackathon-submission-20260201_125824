"""Market Research and Analysis Module for Dhandost Financial Assistant"""

from .market_tools import (
    get_stock_quote,
    get_market_news,
    research_stock,
    predict_market_trends,
    get_portfolio_recommendations,
    compare_stocks,
    lambda_handler
)

__all__ = [
    'get_stock_quote',
    'get_market_news',
    'research_stock',
    'predict_market_trends',
    'get_portfolio_recommendations',
    'compare_stocks',
    'lambda_handler'
]
