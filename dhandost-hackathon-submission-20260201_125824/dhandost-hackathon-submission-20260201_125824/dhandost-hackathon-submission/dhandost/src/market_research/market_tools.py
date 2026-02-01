"""
Market Research and Analysis Tools for Dhandost Financial Assistant
Uses Perplexity AI and Finnhub API for real-time market intelligence.

Capabilities:
- Real-time stock quotes and market data
- Market news and sentiment analysis
- Stock research and recommendations
- Market trends and predictions
- Portfolio-based stock recommendations
"""

import os
import json
import logging
import requests
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

# API Configuration
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")

PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"
FINNHUB_BASE_URL = "https://finnhub.io/api/v1"


class MarketResearchClient:
    """Client for market research using Perplexity and Finnhub APIs."""
    
    def __init__(self, perplexity_key: Optional[str] = None, finnhub_key: Optional[str] = None):
        self.perplexity_key = perplexity_key or PERPLEXITY_API_KEY
        self.finnhub_key = finnhub_key or FINNHUB_API_KEY
        
        if not self.perplexity_key:
            logger.warning("Perplexity API key not configured")
        if not self.finnhub_key:
            logger.warning("Finnhub API key not configured")
    
    def _call_perplexity(self, system_prompt: str, user_query: str, model: str = "sonar-pro") -> Dict:
        """Make a call to Perplexity API."""
        if not self.perplexity_key:
            return {"error": "Perplexity API key not configured"}
        
        try:
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_query}
                ]
            }
            
            headers = {
                "Authorization": f"Bearer {self.perplexity_key}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(PERPLEXITY_API_URL, json=payload, headers=headers, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            content = result['choices'][0]['message']['content']
            citations = result.get('citations', [])
            
            return {
                "success": True,
                "content": content,
                "citations": citations
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Perplexity API error: {e}")
            return {"error": f"Perplexity API request failed: {str(e)}"}
        except Exception as e:
            logger.error(f"Unexpected error calling Perplexity: {e}")
            return {"error": f"Unexpected error: {str(e)}"}
    
    def _call_finnhub(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make a call to Finnhub API."""
        if not self.finnhub_key:
            return {"error": "Finnhub API key not configured"}
        
        try:
            url = f"{FINNHUB_BASE_URL}/{endpoint}"
            params = params or {}
            params['token'] = self.finnhub_key
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            return {
                "success": True,
                "data": response.json()
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Finnhub API error: {e}")
            return {"error": f"Finnhub API request failed: {str(e)}"}
        except Exception as e:
            logger.error(f"Unexpected error calling Finnhub: {e}")
            return {"error": f"Unexpected error: {str(e)}"}


# Tool implementations
def get_stock_quote(user_id: str, symbol: str) -> Dict[str, Any]:
    """
    Get real-time stock quote for a given symbol.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        symbol: Stock symbol (e.g., 'AAPL', 'TSLA', 'RELIANCE.NS')
    
    Returns:
        Dictionary containing current price, change, volume, and other metrics
    """
    logger.info(f"Getting stock quote for {symbol} (user: {user_id})")
    
    client = MarketResearchClient()
    symbol = symbol.upper()
    
    # Try Finnhub first for structured data
    result = client._call_finnhub('quote', {'symbol': symbol})
    
    if result.get('success'):
        data = result['data']
        return {
            "user_id": user_id,
            "symbol": symbol,
            "timestamp": datetime.utcnow().isoformat(),
            "price": data.get('c'),  # current price
            "change": data.get('d'),  # change
            "percent_change": data.get('dp'),  # percent change
            "high": data.get('h'),  # day high
            "low": data.get('l'),  # day low
            "open": data.get('o'),  # open price
            "previous_close": data.get('pc'),  # previous close
            "source": "Finnhub"
        }
    
    # Fallback to Perplexity for more context
    perplexity_result = client._call_perplexity(
        system_prompt="You are a financial data provider. Provide current stock price and key metrics in a concise format.",
        user_query=f"What is the current stock price and key metrics for {symbol}?"
    )
    
    if perplexity_result.get('success'):
        return {
            "user_id": user_id,
            "symbol": symbol,
            "timestamp": datetime.utcnow().isoformat(),
            "summary": perplexity_result['content'],
            "citations": perplexity_result.get('citations', []),
            "source": "Perplexity"
        }
    
    return {
        "error": "Failed to fetch stock quote",
        "user_id": user_id,
        "symbol": symbol
    }


def get_market_news(user_id: str, category: str = "general", limit: int = 10) -> Dict[str, Any]:
    """
    Get latest market news and updates.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        category: News category (general, forex, crypto, merger)
        limit: Number of news items to return (default: 10)
    
    Returns:
        Dictionary containing news articles with headlines, summaries, and sources
    """
    logger.info(f"Getting market news for category: {category} (user: {user_id})")
    
    client = MarketResearchClient()
    
    # Try Finnhub for structured news
    result = client._call_finnhub('news', {'category': category})
    
    if result.get('success'):
        news_items = result['data'][:limit]
        return {
            "user_id": user_id,
            "category": category,
            "timestamp": datetime.utcnow().isoformat(),
            "count": len(news_items),
            "news": news_items,
            "source": "Finnhub"
        }
    
    # Fallback to Perplexity for curated news
    perplexity_result = client._call_perplexity(
        system_prompt="You are a financial news aggregator. Provide top recent market news in a structured format with headlines and brief summaries.",
        user_query=f"Get top {limit} recent financial news for category: {category}"
    )
    
    if perplexity_result.get('success'):
        return {
            "user_id": user_id,
            "category": category,
            "timestamp": datetime.utcnow().isoformat(),
            "content": perplexity_result['content'],
            "citations": perplexity_result.get('citations', []),
            "source": "Perplexity"
        }
    
    return {
        "error": "Failed to fetch market news",
        "user_id": user_id,
        "category": category
    }


def research_stock(user_id: str, symbol: str, analysis_type: str = "comprehensive") -> Dict[str, Any]:
    """
    Perform comprehensive stock research and analysis.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        symbol: Stock symbol to research
        analysis_type: Type of analysis (comprehensive, technical, fundamental, sentiment)
    
    Returns:
        Dictionary containing detailed stock analysis, recommendations, and insights
    """
    logger.info(f"Researching stock {symbol} with {analysis_type} analysis (user: {user_id})")
    
    client = MarketResearchClient()
    symbol = symbol.upper()
    
    # Construct analysis prompt based on type
    analysis_prompts = {
        "comprehensive": f"Provide a comprehensive analysis of {symbol} stock including: current price, recent performance, key financial metrics, growth prospects, risks, and investment recommendation.",
        "technical": f"Provide technical analysis of {symbol} stock including: price trends, support/resistance levels, momentum indicators, and short-term trading outlook.",
        "fundamental": f"Provide fundamental analysis of {symbol} stock including: valuation metrics (P/E, P/B, etc.), revenue/earnings growth, competitive position, and long-term investment thesis.",
        "sentiment": f"Analyze market sentiment for {symbol} stock including: analyst ratings, institutional activity, social media sentiment, and recent news impact."
    }
    
    query = analysis_prompts.get(analysis_type, analysis_prompts["comprehensive"])
    
    result = client._call_perplexity(
        system_prompt="""You are an expert financial analyst. Provide detailed, data-driven stock analysis.
        
        Format your response with:
        - Clear sections with headers
        - Key metrics in bullet points
        - Specific numbers and percentages
        - Clear recommendation (Buy/Hold/Sell) with reasoning
        - Risk factors to consider
        
        Be concise but thorough. Avoid generic advice.""",
        user_query=query
    )
    
    if result.get('success'):
        return {
            "user_id": user_id,
            "symbol": symbol,
            "analysis_type": analysis_type,
            "timestamp": datetime.utcnow().isoformat(),
            "analysis": result['content'],
            "citations": result.get('citations', []),
            "source": "Perplexity"
        }
    
    return {
        "error": "Failed to research stock",
        "user_id": user_id,
        "symbol": symbol
    }


def predict_market_trends(user_id: str, timeframe: str = "1_week", focus: str = "general") -> Dict[str, Any]:
    """
    Predict market trends and identify potential opportunities/risks.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        timeframe: Prediction timeframe (1_week, 1_month, 3_months, 6_months)
        focus: Focus area (general, tech, finance, energy, healthcare)
    
    Returns:
        Dictionary containing market predictions, trends, and recommendations
    """
    logger.info(f"Predicting market trends for {timeframe} in {focus} sector (user: {user_id})")
    
    client = MarketResearchClient()
    
    timeframe_map = {
        "1_week": "next 1 week",
        "1_month": "next 1 month",
        "3_months": "next 3 months",
        "6_months": "next 6 months"
    }
    
    timeframe_text = timeframe_map.get(timeframe, "near term")
    
    query = f"""Analyze and predict market trends for the {timeframe_text} focusing on {focus} sector.
    
    Include:
    1. Overall market outlook and key drivers
    2. Stocks likely to perform well (with specific tickers)
    3. Stocks likely to underperform or face headwinds
    4. Key events or catalysts to watch
    5. Risk factors and potential market corrections
    
    Provide specific, actionable insights with reasoning."""
    
    result = client._call_perplexity(
        system_prompt="""You are a market analyst specializing in trend prediction and opportunity identification.
        
        Provide data-driven predictions with:
        - Specific stock tickers and sectors
        - Clear reasoning based on fundamentals, technicals, or catalysts
        - Probability assessments where possible
        - Risk warnings for speculative predictions
        
        Be realistic and balanced. Acknowledge uncertainty.""",
        user_query=query
    )
    
    if result.get('success'):
        return {
            "user_id": user_id,
            "timeframe": timeframe,
            "focus": focus,
            "timestamp": datetime.utcnow().isoformat(),
            "predictions": result['content'],
            "citations": result.get('citations', []),
            "source": "Perplexity"
        }
    
    return {
        "error": "Failed to predict market trends",
        "user_id": user_id,
        "timeframe": timeframe
    }


def get_portfolio_recommendations(
    user_id: str,
    portfolio_context: Optional[Dict] = None,
    investment_goal: str = "growth",
    risk_tolerance: str = "moderate"
) -> Dict[str, Any]:
    """
    Get personalized stock recommendations based on user's portfolio and preferences.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        portfolio_context: Optional current portfolio data from Fi Money
        investment_goal: Investment goal (growth, income, balanced, aggressive)
        risk_tolerance: Risk tolerance (conservative, moderate, aggressive)
    
    Returns:
        Dictionary containing personalized stock recommendations with reasoning
    """
    logger.info(f"Getting portfolio recommendations for user: {user_id}")
    
    client = MarketResearchClient()
    
    # Build context from portfolio if available
    context_str = ""
    if portfolio_context:
        context_str = f"""
        Current Portfolio Context:
        - Total Assets: {portfolio_context.get('total_assets', 'N/A')}
        - Current Equity Allocation: {portfolio_context.get('equity_percent', 'N/A')}%
        - Existing Holdings: {json.dumps(portfolio_context.get('holdings', []), indent=2)}
        """
    else:
        context_str = "No existing portfolio data available. Provide general recommendations."
    
    query = f"""Based on the following profile, recommend specific stocks to invest in:
    
    Investment Goal: {investment_goal}
    Risk Tolerance: {risk_tolerance}
    {context_str}
    
    Provide:
    1. Top 5-7 stock recommendations with specific tickers
    2. Reasoning for each recommendation (why it fits the profile)
    3. Suggested allocation percentage for each
    4. Diversification strategy across sectors
    5. Entry strategy and price targets
    6. Risks to consider for each recommendation
    
    Be specific and actionable. Consider current market conditions."""
    
    result = client._call_perplexity(
        system_prompt="""You are a portfolio advisor specializing in personalized stock recommendations.
        
        Provide recommendations that:
        - Match the user's risk tolerance and goals
        - Complement existing holdings (avoid over-concentration)
        - Are diversified across sectors and market caps
        - Have clear entry/exit strategies
        - Include both growth and stability considerations
        
        Format recommendations clearly with ticker symbols, allocation %, and reasoning.""",
        user_query=query
    )
    
    if result.get('success'):
        return {
            "user_id": user_id,
            "investment_goal": investment_goal,
            "risk_tolerance": risk_tolerance,
            "timestamp": datetime.utcnow().isoformat(),
            "recommendations": result['content'],
            "citations": result.get('citations', []),
            "portfolio_considered": bool(portfolio_context),
            "source": "Perplexity"
        }
    
    return {
        "error": "Failed to generate recommendations",
        "user_id": user_id
    }


def compare_stocks(user_id: str, symbols: List[str], comparison_type: str = "comprehensive") -> Dict[str, Any]:
    """
    Compare multiple stocks across various metrics.
    
    Args:
        user_id: User identifier for multi-tenant isolation
        symbols: List of stock symbols to compare
        comparison_type: Type of comparison (comprehensive, valuation, growth, risk)
    
    Returns:
        Dictionary containing side-by-side comparison and recommendation
    """
    logger.info(f"Comparing stocks {symbols} (user: {user_id})")
    
    if not symbols or len(symbols) < 2:
        return {
            "error": "At least 2 stocks required for comparison",
            "user_id": user_id
        }
    
    client = MarketResearchClient()
    symbols_str = ", ".join([s.upper() for s in symbols])
    
    comparison_prompts = {
        "comprehensive": f"Compare {symbols_str} across all key metrics: valuation, growth, profitability, risk, and investment outlook.",
        "valuation": f"Compare valuation metrics for {symbols_str}: P/E, P/B, P/S ratios, and determine which offers better value.",
        "growth": f"Compare growth prospects for {symbols_str}: revenue growth, earnings growth, market opportunity, and future potential.",
        "risk": f"Compare risk profiles for {symbols_str}: volatility, debt levels, competitive risks, and overall risk-adjusted returns."
    }
    
    query = comparison_prompts.get(comparison_type, comparison_prompts["comprehensive"])
    query += "\n\nProvide a clear winner recommendation with reasoning."
    
    result = client._call_perplexity(
        system_prompt="""You are a financial analyst specializing in comparative stock analysis.
        
        Provide:
        - Side-by-side comparison in table format where possible
        - Specific numbers and metrics
        - Clear pros/cons for each stock
        - Final recommendation with reasoning
        
        Be objective and data-driven.""",
        user_query=query
    )
    
    if result.get('success'):
        return {
            "user_id": user_id,
            "symbols": [s.upper() for s in symbols],
            "comparison_type": comparison_type,
            "timestamp": datetime.utcnow().isoformat(),
            "comparison": result['content'],
            "citations": result.get('citations', []),
            "source": "Perplexity"
        }
    
    return {
        "error": "Failed to compare stocks",
        "user_id": user_id,
        "symbols": symbols
    }


# Lambda handler for MCP Gateway integration
def lambda_handler(event: Dict, context: Any) -> Dict:
    """
    Lambda handler for Market Research MCP tools.
    Called by AgentCore Gateway via MCP protocol.
    """
    logger.info(f"Market Research Lambda invoked with event: {json.dumps(event)}")
    
    tool_name = event.get("name")
    params = event.get("arguments", {})
    
    # Map tool names to functions
    tools = {
        "get_stock_quote": get_stock_quote,
        "get_market_news": get_market_news,
        "research_stock": research_stock,
        "predict_market_trends": predict_market_trends,
        "get_portfolio_recommendations": get_portfolio_recommendations,
        "compare_stocks": compare_stocks,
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
    
    # Set API keys for testing (DO NOT commit real keys).
    # For local testing, set environment variables or use a `.env` file (add it to .gitignore).
    # Example (PowerShell): $env:PERPLEXITY_API_KEY = 'your_key_here'; $env:FINNHUB_API_KEY = 'your_key_here'
    # Alternatively, install python-dotenv and load a local `.env` (do not commit it).
    
    user_id = "test-user-001"
    
    print("=" * 60)
    print("Testing Market Research Tools")
    print("=" * 60)
    
    print("\n1. Get Stock Quote:")
    result = get_stock_quote(user_id, "AAPL")
    print(json.dumps(result, indent=2))
    
    print("\n2. Get Market News:")
    result = get_market_news(user_id, "general", limit=5)
    print(json.dumps(result, indent=2))
    
    print("\n3. Research Stock:")
    result = research_stock(user_id, "TSLA", "comprehensive")
    print(json.dumps(result, indent=2))
