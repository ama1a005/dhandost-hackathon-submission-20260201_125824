"""
Financial Assistant Backend API
A comprehensive REST API for financial management, serving both UI and AI Agent.

This backend provides:
- RESTful API endpoints for frontend applications
- Lambda function handlers for AgentCore Gateway (MCP tools)
- Shared business logic between both interfaces
"""

from chalice import Chalice, Response, CORSConfig, AuthResponse, BadRequestError, NotFoundError
import json
import boto3
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict
import uuid
import hashlib
import re
from typing import Optional, Dict, List, Any
import os

app = Chalice(app_name='FinancialAssistantBackend')

# CORS Configuration for frontend
cors_config = CORSConfig(
    allow_origin='https://dhandost-theta.vercel.app',  # Production domain
    allow_headers=['Content-Type', 'Authorization', 'X-User-Id', 'X-Access-Token', 'X-Id-Token'],
    max_age=600,
    expose_headers=['X-Request-Id'],
    allow_credentials=True
)

# DynamoDB setup
dynamodb = boto3.resource('dynamodb')

# Table names from environment or defaults
TRANSACTIONS_TABLE = os.environ.get('TRANSACTIONS_TABLE', 'financial_assistant_transactions')
BUDGETS_TABLE = os.environ.get('BUDGETS_TABLE', 'financial_assistant_budgets')
USERS_TABLE = os.environ.get('USERS_TABLE', 'financial_assistant_users')
SPLIT_TRANSACTIONS_TABLE = os.environ.get('SPLIT_TRANSACTIONS_TABLE', 'financial_assistant_split_transactions')
RECURRING_TABLE = os.environ.get('RECURRING_TABLE', 'financial_assistant_recurring')

# Category classification keywords
CATEGORY_KEYWORDS = {
    'groceries': ['grocery', 'supermarket', 'walmart', 'costco', 'whole foods', 'trader joe', 'aldi', 'kroger', 'safeway', 'food', 'market'],
    'dining': ['restaurant', 'cafe', 'coffee', 'starbucks', 'mcdonalds', 'burger', 'pizza', 'sushi', 'doordash', 'uber eats', 'grubhub', 'dining'],
    'transportation': ['uber', 'lyft', 'gas', 'fuel', 'parking', 'toll', 'transit', 'metro', 'bus', 'train', 'airline', 'flight'],
    'utilities': ['electric', 'water', 'gas bill', 'internet', 'phone', 'mobile', 'utility', 'power', 'energy'],
    'entertainment': ['netflix', 'spotify', 'hulu', 'disney', 'movie', 'theater', 'concert', 'gaming', 'playstation', 'xbox', 'steam'],
    'shopping': ['amazon', 'target', 'mall', 'clothing', 'fashion', 'shoes', 'electronics', 'best buy', 'apple store'],
    'healthcare': ['pharmacy', 'doctor', 'hospital', 'medical', 'dental', 'vision', 'health', 'medicine', 'cvs', 'walgreens'],
    'education': ['tuition', 'school', 'college', 'university', 'course', 'udemy', 'coursera', 'book', 'learning'],
    'housing': ['rent', 'mortgage', 'home', 'apartment', 'property', 'maintenance', 'repair', 'insurance'],
    'income': ['salary', 'paycheck', 'deposit', 'refund', 'dividend', 'interest', 'bonus', 'commission', 'freelance'],
    'transfer': ['transfer', 'venmo', 'zelle', 'paypal', 'cash app', 'wire'],
    'subscriptions': ['subscription', 'membership', 'premium', 'monthly', 'annual fee'],
    'investments': ['investment', 'stock', 'crypto', 'bitcoin', 'trading', 'brokerage', 'etf', 'mutual fund'],
    'personal_care': ['salon', 'spa', 'gym', 'fitness', 'beauty', 'haircut', 'massage'],
    'other': []
}

# All categories list
ALL_CATEGORIES = list(CATEGORY_KEYWORDS.keys())


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder for Decimal types"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)


def json_response(data: dict, status_code: int = 200) -> Response:
    """Create a JSON response with proper encoding"""
    return Response(
        body=json.dumps(data, cls=DecimalEncoder),
        status_code=status_code,
        headers={'Content-Type': 'application/json'}
    )


def json_data(data: dict) -> dict:
    """Convert response to JSON-serializable format (for Lambda functions)"""
    return json.loads(json.dumps(data, cls=DecimalEncoder))


def get_table(table_name: str):
    """Get DynamoDB table reference"""
    return dynamodb.Table(table_name)


def get_user_id() -> str:
    """
    Get user ID from request headers for multi-tenant data isolation.
    
    Priority:
    1. X-User-Id header (sent by frontend)
    2. Sub claim from JWT token (if available via API Gateway authorizer)
    3. Default fallback
    """
    request = app.current_request
    if request:
        # Check headers (Chalice lowercases header names)
        if request.headers:
            # Check for explicit user ID header
            user_id = request.headers.get('x-user-id')
            if user_id and user_id != '':
                return user_id
            
            # Check for JWT sub claim from API Gateway authorizer
            # This is set when using Cognito authorizer
            auth_context = request.context.get('authorizer', {}) if request.context else {}
            if auth_context.get('claims', {}).get('sub'):
                return auth_context['claims']['sub']
    
    return 'default_user'


def classify_transaction(description: str, merchant: str = "") -> str:
    """Classify a transaction into a category based on description and merchant"""
    text = f"{description} {merchant}".lower()
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        if category == 'other':
            continue
        for keyword in keywords:
            if keyword in text:
                return category
    return 'other'


def calculate_statistics(amounts: List[float]) -> Dict:
    """Calculate basic statistics for a list of amounts"""
    if not amounts:
        return {'mean': 0, 'std': 0, 'min': 0, 'max': 0, 'count': 0}
    
    n = len(amounts)
    mean = sum(amounts) / n
    variance = sum((x - mean) ** 2 for x in amounts) / n if n > 1 else 0
    std = variance ** 0.5
    
    return {
        'mean': round(mean, 2),
        'std': round(std, 2),
        'min': round(min(amounts), 2),
        'max': round(max(amounts), 2),
        'count': n
    }


def generate_mock_transactions(user_id: str, count: int = 20) -> List[dict]:
    """Generate mock transactions for development/testing"""
    categories = list(CATEGORY_KEYWORDS.keys())
    merchants = {
        'groceries': ['Walmart', 'Whole Foods', 'Costco'],
        'dining': ['Starbucks', 'Chipotle', 'Local Restaurant'],
        'transportation': ['Uber', 'Shell Gas', 'Metro Transit'],
        'utilities': ['Electric Company', 'Internet Provider', 'Phone Bill'],
        'entertainment': ['Netflix', 'Spotify', 'Movie Theater'],
        'income': ['Employer Inc', 'Freelance Client', 'Investment Dividend'],
        'shopping': ['Amazon', 'Target', 'Best Buy'],
        'healthcare': ['CVS Pharmacy', 'Doctor Office', 'Dental Care']
    }
    
    transactions = []
    base_date = datetime.now()
    
    for i in range(count):
        category = categories[i % len(categories)]
        is_income = category == 'income'
        merchant_list = merchants.get(category, ['General Store'])
        
        txn = {
            'user_id': user_id,
            'transaction_id': str(uuid.uuid4()),
            'amount': round((3000 + (i * 200)) if is_income else (15 + (i * 8)), 2),
            'description': f"{'Payment from' if is_income else 'Purchase at'} {merchant_list[i % len(merchant_list)]}",
            'merchant': merchant_list[i % len(merchant_list)],
            'transaction_type': 'income' if is_income else 'expense',
            'category': category,
            'date': (base_date - timedelta(days=i)).isoformat(),
            'location': 'New York, NY',
            'created_at': datetime.now().isoformat(),
            'tags': [],
            'notes': ''
        }
        transactions.append(txn)
    
    return transactions


def generate_mock_budgets(user_id: str) -> List[dict]:
    """Generate mock budgets for development/testing"""
    return [
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'groceries', 'amount': 500, 'period': 'monthly', 'spent': 350, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'dining', 'amount': 200, 'period': 'monthly', 'spent': 180, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'entertainment', 'amount': 150, 'period': 'monthly', 'spent': 75, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'transportation', 'amount': 300, 'period': 'monthly', 'spent': 250, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'shopping', 'amount': 400, 'period': 'monthly', 'spent': 420, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'utilities', 'amount': 250, 'period': 'monthly', 'spent': 230, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'healthcare', 'amount': 200, 'period': 'monthly', 'spent': 50, 'is_active': True},
    ]


# =============================================================================
# REST API ENDPOINTS - For Frontend UI
# =============================================================================

# -----------------------------------------------------------------------------
# Health & Info Endpoints
# -----------------------------------------------------------------------------

@app.route('/', cors=cors_config)
def index():
    """API info and health check"""
    return {
        'service': 'Financial Assistant API',
        'version': '1.0.0',
        'status': 'healthy',
        'endpoints': {
            'transactions': '/api/transactions',
            'budgets': '/api/budgets',
            'categories': '/api/categories',
            'insights': '/api/insights',
            'forecast': '/api/forecast',
            'splits': '/api/splits',
            'analysis': '/api/analysis'
        }
    }


@app.route('/health', cors=cors_config)
def health():
    """Detailed health check"""
    return {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'components': {
            'api': 'healthy',
            'database': 'mock_mode'  # Change to 'connected' when DynamoDB is configured
        }
    }


# -----------------------------------------------------------------------------
# Transaction Endpoints
# -----------------------------------------------------------------------------

@app.route('/api/transactions', methods=['GET'], cors=cors_config)
def list_transactions_api():
    """
    List transactions with optional filtering
    
    Query Parameters:
    - start_date: Filter by start date (YYYY-MM-DD)
    - end_date: Filter by end date (YYYY-MM-DD)
    - category: Filter by category
    - type: Filter by transaction type (income/expense)
    - limit: Maximum number of results (default: 50)
    - offset: Pagination offset
    """
    user_id = get_user_id()
    params = app.current_request.query_params or {}
    
    start_date = params.get('start_date')
    end_date = params.get('end_date')
    category = params.get('category')
    transaction_type = params.get('type')
    limit = int(params.get('limit', 50))
    offset = int(params.get('offset', 0))
    
    try:
        table = get_table(TRANSACTIONS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id},
            ScanIndexForward=False
        )
        items = response.get('Items', [])
    except Exception:
        # Use mock data if DynamoDB not configured
        items = generate_mock_transactions(user_id, 30)
    
    # Apply filters
    if start_date:
        items = [i for i in items if i.get('date', '')[:10] >= start_date]
    if end_date:
        items = [i for i in items if i.get('date', '')[:10] <= end_date]
    if category:
        items = [i for i in items if i.get('category') == category]
    if transaction_type:
        items = [i for i in items if i.get('transaction_type') == transaction_type]
    
    # Pagination
    total = len(items)
    items = items[offset:offset + limit]
    
    return json_response({
        'success': True,
        'data': items,
        'pagination': {
            'total': total,
            'limit': limit,
            'offset': offset,
            'has_more': offset + limit < total
        }
    })


@app.route('/api/transactions', methods=['POST'], cors=cors_config)
def create_transaction_api():
    """Create a new transaction"""
    user_id = get_user_id()
    body = app.current_request.json_body
    
    if not body:
        raise BadRequestError("Request body is required")
    
    transaction_id = body.get('transaction_id', str(uuid.uuid4()))
    amount = float(body.get('amount', 0))
    description = body.get('description', '')
    merchant = body.get('merchant', '')
    transaction_type = body.get('transaction_type', 'expense')
    date = body.get('date', datetime.now().isoformat())
    category = body.get('category') or classify_transaction(description, merchant)
    
    transaction = {
        'user_id': user_id,
        'transaction_id': transaction_id,
        'amount': Decimal(str(amount)),
        'description': description,
        'merchant': merchant,
        'transaction_type': transaction_type,
        'category': category,
        'date': date,
        'location': body.get('location', ''),
        'tags': body.get('tags', []),
        'notes': body.get('notes', ''),
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }
    
    try:
        table = get_table(TRANSACTIONS_TABLE)
        table.put_item(Item=transaction)
    except Exception:
        pass  # Mock mode
    
    return json_response({
        'success': True,
        'message': 'Transaction created successfully',
        'data': transaction
    }, status_code=201)


@app.route('/api/transactions/{transaction_id}', methods=['GET'], cors=cors_config)
def get_transaction_api(transaction_id):
    """Get a specific transaction by ID"""
    user_id = get_user_id()
    
    try:
        table = get_table(TRANSACTIONS_TABLE)
        response = table.get_item(Key={'user_id': user_id, 'transaction_id': transaction_id})
        item = response.get('Item')
        if item:
            return json_response({'success': True, 'data': item})
    except Exception:
        pass
    
    raise NotFoundError(f"Transaction {transaction_id} not found")


@app.route('/api/transactions/{transaction_id}', methods=['PUT'], cors=cors_config)
def update_transaction_api(transaction_id):
    """Update a transaction"""
    user_id = get_user_id()
    body = app.current_request.json_body
    
    if not body:
        raise BadRequestError("Request body is required")
    
    body['updated_at'] = datetime.now().isoformat()
    body['user_id'] = user_id
    body['transaction_id'] = transaction_id
    
    # Re-classify if description or merchant changed
    if 'description' in body or 'merchant' in body:
        if not body.get('category'):
            body['category'] = classify_transaction(
                body.get('description', ''),
                body.get('merchant', '')
            )
    
    try:
        table = get_table(TRANSACTIONS_TABLE)
        table.put_item(Item=body)
    except Exception:
        pass
    
    return json_response({
        'success': True,
        'message': 'Transaction updated successfully',
        'data': body
    })


@app.route('/api/transactions/{transaction_id}', methods=['DELETE'], cors=cors_config)
def delete_transaction_api(transaction_id):
    """Delete a transaction"""
    user_id = get_user_id()
    
    try:
        table = get_table(TRANSACTIONS_TABLE)
        table.delete_item(Key={'user_id': user_id, 'transaction_id': transaction_id})
    except Exception:
        pass
    
    return json_response({
        'success': True,
        'message': 'Transaction deleted successfully'
    })


@app.route('/api/transactions/aggregate', methods=['GET'], cors=cors_config)
def aggregate_transactions_api():
    """
    Aggregate transactions by various dimensions
    
    Query Parameters:
    - group_by: category, type, month, week (default: category)
    - start_date: Filter start date
    - end_date: Filter end date
    """
    user_id = get_user_id()
    params = app.current_request.query_params or {}
    
    group_by = params.get('group_by', 'category')
    
    # Get transactions
    try:
        table = get_table(TRANSACTIONS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        transactions = response.get('Items', [])
    except Exception:
        transactions = generate_mock_transactions(user_id, 30)
    
    # Apply date filters
    start_date = params.get('start_date')
    end_date = params.get('end_date')
    if start_date:
        transactions = [t for t in transactions if t.get('date', '')[:10] >= start_date]
    if end_date:
        transactions = [t for t in transactions if t.get('date', '')[:10] <= end_date]
    
    # Aggregate
    aggregation = defaultdict(lambda: {'total': 0, 'count': 0, 'items': []})
    
    for txn in transactions:
        if group_by == 'category':
            key = txn.get('category', 'other')
        elif group_by == 'type':
            key = txn.get('transaction_type', 'expense')
        elif group_by == 'month':
            key = txn.get('date', '')[:7]
        elif group_by == 'week':
            try:
                date_obj = datetime.fromisoformat(txn.get('date', '')[:10])
                week_start = date_obj - timedelta(days=date_obj.weekday())
                key = week_start.strftime('%Y-%m-%d')
            except:
                key = 'unknown'
        else:
            key = 'all'
        
        amount = float(txn.get('amount', 0))
        aggregation[key]['total'] += amount
        aggregation[key]['count'] += 1
    
    result = []
    for key, data in aggregation.items():
        result.append({
            'group': key,
            'total': round(data['total'], 2),
            'count': data['count'],
            'average': round(data['total'] / data['count'], 2) if data['count'] > 0 else 0
        })
    
    result.sort(key=lambda x: x['total'], reverse=True)
    
    return json_response({
        'success': True,
        'data': result,
        'group_by': group_by
    })


@app.route('/api/transactions/summary', methods=['GET'], cors=cors_config)
def get_transaction_summary_api():
    """Get income vs expense summary"""
    user_id = get_user_id()
    params = app.current_request.query_params or {}
    
    try:
        table = get_table(TRANSACTIONS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        transactions = response.get('Items', [])
    except Exception:
        transactions = generate_mock_transactions(user_id, 30)
    
    # Apply date filters
    start_date = params.get('start_date')
    end_date = params.get('end_date')
    if start_date:
        transactions = [t for t in transactions if t.get('date', '')[:10] >= start_date]
    if end_date:
        transactions = [t for t in transactions if t.get('date', '')[:10] <= end_date]
    
    income = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'income')
    expenses = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'expense')
    
    return json_response({
        'success': True,
        'data': {
            'total_income': round(income, 2),
            'total_expenses': round(expenses, 2),
            'net_savings': round(income - expenses, 2),
            'savings_rate': round((income - expenses) / income * 100, 2) if income > 0 else 0,
            'expense_to_income_ratio': round(expenses / income * 100, 2) if income > 0 else 0,
            'transaction_count': len(transactions)
        }
    })


# -----------------------------------------------------------------------------
# Category Endpoints
# -----------------------------------------------------------------------------

@app.route('/api/categories', methods=['GET'], cors=cors_config)
def list_categories_api():
    """List all available categories"""
    return json_response({
        'success': True,
        'data': {
            'categories': ALL_CATEGORIES,
            'category_keywords': CATEGORY_KEYWORDS
        }
    })


@app.route('/api/categories/classify', methods=['POST'], cors=cors_config)
def classify_transaction_api():
    """Classify a transaction description into a category"""
    body = app.current_request.json_body
    
    if not body:
        raise BadRequestError("Request body is required")
    
    description = body.get('description', '')
    merchant = body.get('merchant', '')
    
    category = classify_transaction(description, merchant)
    
    # Calculate confidence
    text = f"{description} {merchant}".lower()
    matches = sum(1 for k in CATEGORY_KEYWORDS.get(category, []) if k in text)
    confidence = min(0.95, 0.5 + (matches * 0.15))
    
    # Get alternative suggestions
    suggestions = []
    for cat, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for k in keywords if k in text)
        if score > 0:
            suggestions.append({'category': cat, 'score': score})
    suggestions.sort(key=lambda x: x['score'], reverse=True)
    
    return json_response({
        'success': True,
        'data': {
            'category': category,
            'confidence': round(confidence, 2),
            'suggestions': suggestions[:5]
        }
    })


# -----------------------------------------------------------------------------
# Budget Endpoints
# -----------------------------------------------------------------------------

@app.route('/api/budgets', methods=['GET'], cors=cors_config)
def list_budgets_api():
    """List all budgets for the user"""
    user_id = get_user_id()
    
    try:
        table = get_table(BUDGETS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        budgets = response.get('Items', [])
    except Exception:
        budgets = generate_mock_budgets(user_id)
    
    return json_response({
        'success': True,
        'data': budgets
    })


@app.route('/api/budgets', methods=['POST'], cors=cors_config)
def create_budget_api():
    """Create a new budget"""
    user_id = get_user_id()
    body = app.current_request.json_body
    
    if not body:
        raise BadRequestError("Request body is required")
    
    budget = {
        'user_id': user_id,
        'budget_id': body.get('budget_id', str(uuid.uuid4())),
        'category': body.get('category', 'general'),
        'amount': Decimal(str(body.get('amount', 0))),
        'period': body.get('period', 'monthly'),
        'spent': Decimal('0'),
        'is_active': True,
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }
    
    try:
        table = get_table(BUDGETS_TABLE)
        table.put_item(Item=budget)
    except Exception:
        pass
    
    return json_response({
        'success': True,
        'message': 'Budget created successfully',
        'data': budget
    }, status_code=201)


@app.route('/api/budgets/{budget_id}', methods=['PUT'], cors=cors_config)
def update_budget_api(budget_id):
    """Update a budget"""
    user_id = get_user_id()
    body = app.current_request.json_body
    
    if not body:
        raise BadRequestError("Request body is required")
    
    body['user_id'] = user_id
    body['budget_id'] = budget_id
    body['updated_at'] = datetime.now().isoformat()
    
    if 'amount' in body:
        body['amount'] = Decimal(str(body['amount']))
    if 'spent' in body:
        body['spent'] = Decimal(str(body['spent']))
    
    try:
        table = get_table(BUDGETS_TABLE)
        table.put_item(Item=body)
    except Exception:
        pass
    
    return json_response({
        'success': True,
        'message': 'Budget updated successfully',
        'data': body
    })


@app.route('/api/budgets/{budget_id}', methods=['DELETE'], cors=cors_config)
def delete_budget_api(budget_id):
    """Delete a budget"""
    user_id = get_user_id()
    
    try:
        table = get_table(BUDGETS_TABLE)
        table.delete_item(Key={'user_id': user_id, 'budget_id': budget_id})
    except Exception:
        pass
    
    return json_response({
        'success': True,
        'message': 'Budget deleted successfully'
    })


@app.route('/api/budgets/tracking', methods=['GET'], cors=cors_config)
def get_budget_tracking_api():
    """Get budget tracking with spending progress"""
    user_id = get_user_id()
    
    # Get budgets
    try:
        table = get_table(BUDGETS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        budgets = response.get('Items', [])
    except Exception:
        budgets = generate_mock_budgets(user_id)
    
    tracking = []
    for budget in budgets:
        spent = float(budget.get('spent', 0))
        limit = float(budget.get('amount', 0))
        remaining = limit - spent
        percentage = (spent / limit * 100) if limit > 0 else 0
        
        status = 'on_track'
        if percentage >= 100:
            status = 'exceeded'
        elif percentage >= 80:
            status = 'warning'
        elif percentage >= 50:
            status = 'moderate'
        
        tracking.append({
            'budget_id': budget.get('budget_id'),
            'category': budget.get('category'),
            'budget': limit,
            'spent': spent,
            'remaining': round(remaining, 2),
            'percentage': round(percentage, 2),
            'status': status,
            'period': budget.get('period', 'monthly')
        })
    
    total_budget = sum(float(b.get('amount', 0)) for b in budgets)
    total_spent = sum(float(b.get('spent', 0)) for b in budgets)
    
    return json_response({
        'success': True,
        'data': {
            'tracking': tracking,
            'summary': {
                'total_budget': round(total_budget, 2),
                'total_spent': round(total_spent, 2),
                'total_remaining': round(total_budget - total_spent, 2),
                'overall_percentage': round(total_spent / total_budget * 100, 2) if total_budget > 0 else 0
            }
        }
    })


@app.route('/api/budgets/adapt', methods=['POST'], cors=cors_config)
def adapt_budgets_api():
    """Adapt budgets based on income change"""
    user_id = get_user_id()
    body = app.current_request.json_body
    
    new_income = float(body.get('new_income', 0))
    old_income = float(body.get('old_income', 0))
    
    if old_income == 0:
        raise BadRequestError("old_income cannot be zero")
    
    income_change_ratio = new_income / old_income
    
    # Get current budgets
    try:
        table = get_table(BUDGETS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        budgets = response.get('Items', [])
    except Exception:
        budgets = generate_mock_budgets(user_id)
    
    adapted_budgets = []
    for budget in budgets:
        old_amount = float(budget.get('amount', 0))
        new_amount = round(old_amount * income_change_ratio, 2)
        
        adapted_budgets.append({
            'budget_id': budget.get('budget_id'),
            'category': budget.get('category'),
            'old_budget': old_amount,
            'new_budget': new_amount,
            'change': round(new_amount - old_amount, 2),
            'change_percentage': round((income_change_ratio - 1) * 100, 2)
        })
    
    return json_response({
        'success': True,
        'data': {
            'income_change': {
                'old_income': old_income,
                'new_income': new_income,
                'change_percentage': round((income_change_ratio - 1) * 100, 2)
            },
            'adapted_budgets': adapted_budgets,
            'recommendation': 'increase' if income_change_ratio > 1 else 'decrease'
        }
    })


# -----------------------------------------------------------------------------
# Forecast Endpoints
# -----------------------------------------------------------------------------

@app.route('/api/forecast/cashflow', methods=['GET'], cors=cors_config)
def get_cashflow_forecast_api():
    """
    Forecast cash flow
    
    Query Parameters:
    - days: Number of days to forecast (default: 30)
    - current_balance: Current balance (required)
    """
    params = app.current_request.query_params or {}
    
    days_ahead = int(params.get('days', 30))
    current_balance = float(params.get('current_balance', 5000))
    user_id = get_user_id()
    
    # TODO: Query real recurring transactions from DynamoDB
    # For now, use empty lists to calculate forecast based on historical data only
    known_expenses = []
    known_income = []
    
    # Calculate average daily expense from historical transactions
    try:
        table = get_table(TRANSACTIONS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        transactions = response.get('Items', [])
        
        if transactions:
            total_expenses = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'expense')
            avg_daily_expense = total_expenses / max(len(transactions), 1)
        else:
            avg_daily_expense = 0
    except Exception:
        avg_daily_expense = 0
    
    forecast = []
    running_balance = current_balance
    today = datetime.now()
    
    for day in range(1, days_ahead + 1):
        date = (today + timedelta(days=day)).strftime('%Y-%m-%d')
        day_of_month = (today + timedelta(days=day)).day
        
        day_income = sum(i['amount'] for i in known_income if i['day'] == day_of_month)
        day_expense = sum(e['amount'] for e in known_expenses if e['day'] == day_of_month)
        
        if day_expense == 0:
            day_expense = avg_daily_expense
        
        net_change = day_income - day_expense
        running_balance += net_change
        
        forecast.append({
            'date': date,
            'day': day,
            'projected_income': round(day_income, 2),
            'projected_expense': round(day_expense, 2),
            'net_change': round(net_change, 2),
            'projected_balance': round(running_balance, 2)
        })
    
    total_income = sum(d['projected_income'] for d in forecast)
    total_expense = sum(d['projected_expense'] for d in forecast)
    min_balance = min(d['projected_balance'] for d in forecast)
    
    return json_response({
        'success': True,
        'data': {
            'forecast': forecast,
            'summary': {
                'current_balance': current_balance,
                'projected_final_balance': round(running_balance, 2),
                'total_projected_income': round(total_income, 2),
                'total_projected_expense': round(total_expense, 2),
                'net_change': round(total_income - total_expense, 2),
                'minimum_balance': round(min_balance, 2),
                'low_balance_warning': min_balance < 500
            }
        }
    })


@app.route('/api/forecast/liquidity', methods=['GET'], cors=cors_config)
def check_liquidity_api():
    """Check liquidity position"""
    params = app.current_request.query_params or {}
    
    current_balance = float(params.get('current_balance', 5000))
    emergency_fund_target = float(params.get('emergency_fund_target', 3000))
    upcoming_expenses = float(params.get('upcoming_expenses', 2000))
    
    available_liquidity = current_balance - upcoming_expenses
    emergency_fund_coverage = current_balance / emergency_fund_target if emergency_fund_target > 0 else 0
    
    if available_liquidity < 0:
        status = 'critical'
        message = 'Insufficient funds for upcoming expenses'
    elif available_liquidity < 500:
        status = 'warning'
        message = 'Low liquidity - consider reducing discretionary spending'
    elif emergency_fund_coverage < 1:
        status = 'caution'
        message = 'Emergency fund below target'
    else:
        status = 'healthy'
        message = 'Liquidity position is healthy'
    
    return json_response({
        'success': True,
        'data': {
            'current_balance': current_balance,
            'upcoming_expenses': upcoming_expenses,
            'available_liquidity': round(available_liquidity, 2),
            'emergency_fund_target': emergency_fund_target,
            'emergency_fund_coverage': round(emergency_fund_coverage * 100, 2),
            'status': status,
            'message': message
        }
    })


# -----------------------------------------------------------------------------
# Insights & Analysis Endpoints
# -----------------------------------------------------------------------------

@app.route('/api/insights', methods=['GET'], cors=cors_config)
def get_insights_api():
    """Get comprehensive financial insights"""
    user_id = get_user_id()
    
    # Get transaction summary
    try:
        table = get_table(TRANSACTIONS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        transactions = response.get('Items', [])
    except Exception:
        transactions = generate_mock_transactions(user_id, 30)
    
    # Get budget tracking
    try:
        budget_table = get_table(BUDGETS_TABLE)
        budget_response = budget_table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        budgets = budget_response.get('Items', [])
    except Exception:
        budgets = generate_mock_budgets(user_id)
    
    # Calculate metrics
    income = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'income')
    expenses = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'expense')
    savings_rate = ((income - expenses) / income * 100) if income > 0 else 0
    
    # Generate insights
    insights = []
    
    # Savings insight
    if savings_rate < 10:
        insights.append({
            'id': str(uuid.uuid4()),
            'type': 'warning',
            'category': 'savings',
            'title': 'Low Savings Rate',
            'message': f'Your savings rate is {savings_rate:.1f}%. Aim for at least 20%.',
            'priority': 'high',
            'action': 'Review expenses and identify areas to cut back'
        })
    elif savings_rate > 30:
        insights.append({
            'id': str(uuid.uuid4()),
            'type': 'positive',
            'category': 'savings',
            'title': 'Excellent Savings Rate',
            'message': f'Your savings rate of {savings_rate:.1f}% is excellent!',
            'priority': 'low',
            'action': 'Consider investing the surplus'
        })
    
    # Budget insights
    for budget in budgets:
        spent = float(budget.get('spent', 0))
        limit = float(budget.get('amount', 0))
        percentage = (spent / limit * 100) if limit > 0 else 0
        
        if percentage > 100:
            insights.append({
                'id': str(uuid.uuid4()),
                'type': 'alert',
                'category': 'budget',
                'title': f'{budget["category"].title()} Budget Exceeded',
                'message': f'You\'ve spent ${spent:.2f} of your ${limit:.2f} budget ({percentage:.1f}%)',
                'priority': 'high',
                'action': f'Reduce {budget["category"]} spending immediately'
            })
        elif percentage > 80:
            insights.append({
                'id': str(uuid.uuid4()),
                'type': 'warning',
                'category': 'budget',
                'title': f'{budget["category"].title()} Budget Warning',
                'message': f'{percentage:.1f}% of budget used',
                'priority': 'medium',
                'action': 'Monitor spending closely'
            })
    
    # Calculate health score
    health_score = 70
    if savings_rate >= 30:
        health_score += 15
    elif savings_rate >= 20:
        health_score += 10
    elif savings_rate >= 10:
        health_score += 5
    elif savings_rate < 0:
        health_score -= 20
    
    exceeded_budgets = sum(1 for b in budgets if float(b.get('spent', 0)) > float(b.get('amount', 0)))
    health_score -= exceeded_budgets * 5
    health_score = max(0, min(100, health_score))
    
    return json_response({
        'success': True,
        'data': {
            'insights': insights,
            'health_score': health_score,
            'summary': {
                'total_income': round(income, 2),
                'total_expenses': round(expenses, 2),
                'net_savings': round(income - expenses, 2),
                'savings_rate': round(savings_rate, 2),
                'budgets_exceeded': exceeded_budgets,
                'total_budgets': len(budgets)
            }
        }
    })


@app.route('/api/analysis/impact', methods=['POST'], cors=cors_config)
def analyze_impact_api():
    """Analyze the impact of a potential transaction"""
    user_id = get_user_id()
    body = app.current_request.json_body
    
    if not body:
        raise BadRequestError("Request body is required")
    
    amount = float(body.get('amount', 0))
    transaction_type = body.get('transaction_type', 'expense')
    category = body.get('category', 'other')
    current_balance = float(body.get('current_balance', 5000))
    
    # Get budget for category
    try:
        budget_table = get_table(BUDGETS_TABLE)
        budget_response = budget_table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        budgets = budget_response.get('Items', [])
    except Exception:
        budgets = generate_mock_budgets(user_id)
    
    category_budget = next((b for b in budgets if b.get('category') == category), None)
    
    # Calculate impacts
    if transaction_type == 'expense':
        new_balance = current_balance - amount
        balance_change = -amount
    else:
        new_balance = current_balance + amount
        balance_change = amount
    
    budget_impact = None
    if category_budget and transaction_type == 'expense':
        new_spent = float(category_budget.get('spent', 0)) + amount
        budget_limit = float(category_budget.get('amount', 0))
        new_percentage = (new_spent / budget_limit * 100) if budget_limit > 0 else 0
        
        budget_impact = {
            'category': category,
            'budget_limit': budget_limit,
            'current_spent': float(category_budget.get('spent', 0)),
            'after_spent': round(new_spent, 2),
            'current_percentage': round(float(category_budget.get('spent', 0)) / budget_limit * 100, 2) if budget_limit > 0 else 0,
            'after_percentage': round(new_percentage, 2),
            'will_exceed': new_percentage > 100
        }
    
    warnings = []
    if new_balance < 500:
        warnings.append({
            'type': 'low_balance',
            'severity': 'high',
            'message': f'Balance will drop below $500 safety threshold'
        })
    
    if budget_impact and budget_impact.get('will_exceed'):
        warnings.append({
            'type': 'budget_exceeded',
            'severity': 'medium',
            'message': f'{category} budget will be exceeded'
        })
    
    balance_drop_percent = (balance_change / current_balance * 100) if current_balance > 0 else 0
    if balance_drop_percent < -20:
        warnings.append({
            'type': 'significant_drop',
            'severity': 'medium',
            'message': f'Transaction represents {abs(balance_drop_percent):.1f}% of current balance'
        })
    
    return json_response({
        'success': True,
        'data': {
            'transaction': {
                'amount': amount,
                'type': transaction_type,
                'category': category
            },
            'balance_impact': {
                'before': current_balance,
                'after': round(new_balance, 2),
                'change': round(balance_change, 2),
                'change_percentage': round(balance_drop_percent, 2)
            },
            'budget_impact': budget_impact,
            'warnings': warnings,
            'recommendation': 'proceed' if len(warnings) == 0 else 'caution' if len(warnings) == 1 else 'reconsider'
        }
    })


@app.route('/api/analysis/anomalies', methods=['GET'], cors=cors_config)
def detect_anomalies_api():
    """Detect anomalies in recent transactions"""
    user_id = get_user_id()
    
    try:
        table = get_table(TRANSACTIONS_TABLE)
        response = table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        transactions = response.get('Items', [])
    except Exception:
        transactions = generate_mock_transactions(user_id, 30)
    
    amounts = [float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'expense']
    stats = calculate_statistics(amounts)
    
    anomalies = []
    for txn in transactions:
        if txn.get('transaction_type') != 'expense':
            continue
            
        amount = float(txn.get('amount', 0))
        flags = []
        risk_score = 0
        
        # Unusual amount check
        if stats['std'] > 0 and abs(amount - stats['mean']) > (3 * stats['std']):
            flags.append('unusual_amount')
            risk_score += 30
        
        # Round amount check
        if amount >= 1000 and amount % 100 == 0:
            flags.append('round_amount')
            risk_score += 10
        
        # Time check
        try:
            txn_time = datetime.fromisoformat(txn.get('date', ''))
            if 1 <= txn_time.hour <= 5:
                flags.append('unusual_time')
                risk_score += 20
        except:
            pass
        
        if flags:
            anomalies.append({
                'transaction_id': txn.get('transaction_id'),
                'amount': amount,
                'description': txn.get('description'),
                'merchant': txn.get('merchant'),
                'date': txn.get('date'),
                'flags': flags,
                'risk_score': min(risk_score, 100)
            })
    
    anomalies.sort(key=lambda x: x['risk_score'], reverse=True)
    
    return json_response({
        'success': True,
        'data': {
            'anomalies': anomalies,
            'count': len(anomalies),
            'statistics': stats
        }
    })


@app.route('/api/analysis/income-expense', methods=['GET'], cors=cors_config)
def get_income_expense_visualization_api():
    """Get data for income vs expense visualization"""
    user_id = get_user_id()
    params = app.current_request.query_params or {}
    
    months = int(params.get('months', 6))
    
    # Generate monthly data
    data = []
    base_date = datetime.now()
    
    for i in range(months):
        month_date = base_date - timedelta(days=30*i)
        month_name = month_date.strftime('%B %Y')
        month_key = month_date.strftime('%Y-%m')
        
        # Mock data with variance
        income = 4500 + (i * 50) - ((i % 3) * 100)
        expenses = 3200 + (i * 30) + ((i % 2) * 200)
        
        data.append({
            'month': month_name,
            'month_key': month_key,
            'income': round(income, 2),
            'expenses': round(expenses, 2),
            'savings': round(income - expenses, 2),
            'savings_rate': round((income - expenses) / income * 100, 2)
        })
    
    data.reverse()
    
    total_income = sum(d['income'] for d in data)
    total_expenses = sum(d['expenses'] for d in data)
    
    return json_response({
        'success': True,
        'data': {
            'monthly_data': data,
            'totals': {
                'total_income': round(total_income, 2),
                'total_expenses': round(total_expenses, 2),
                'total_savings': round(total_income - total_expenses, 2),
                'average_monthly_income': round(total_income / months, 2),
                'average_monthly_expenses': round(total_expenses / months, 2),
                'average_monthly_savings': round((total_income - total_expenses) / months, 2)
            }
        }
    })


# -----------------------------------------------------------------------------
# Split Payment Endpoints
# -----------------------------------------------------------------------------

@app.route('/api/splits', methods=['GET'], cors=cors_config)
def list_splits_api():
    """List split transactions for the user"""
    user_id = get_user_id()
    
    # Mock data
    splits = [
        {
            'split_id': str(uuid.uuid4()),
            'description': 'Dinner at Italian restaurant',
            'total_amount': 150.00,
            'paid_by': user_id,
            'participants': [user_id, 'friend1', 'friend2'],
            'shares': {user_id: 50.00, 'friend1': 50.00, 'friend2': 50.00},
            'status': 'pending',
            'created_at': (datetime.now() - timedelta(days=2)).isoformat()
        },
        {
            'split_id': str(uuid.uuid4()),
            'description': 'Uber ride',
            'total_amount': 45.00,
            'paid_by': 'friend1',
            'participants': [user_id, 'friend1'],
            'shares': {user_id: 22.50, 'friend1': 22.50},
            'status': 'settled',
            'created_at': (datetime.now() - timedelta(days=5)).isoformat()
        }
    ]
    
    return json_response({
        'success': True,
        'data': splits
    })


@app.route('/api/splits', methods=['POST'], cors=cors_config)
def create_split_api():
    """Create a new split transaction"""
    user_id = get_user_id()
    body = app.current_request.json_body
    
    if not body:
        raise BadRequestError("Request body is required")
    
    total_amount = float(body.get('total_amount', 0))
    description = body.get('description', '')
    participants = body.get('participants', [user_id])
    paid_by = body.get('paid_by', user_id)
    split_type = body.get('split_type', 'equal')
    
    # Calculate shares
    if split_type == 'equal':
        per_person = total_amount / len(participants)
        shares = {p: round(per_person, 2) for p in participants}
    elif split_type == 'percentage':
        percentages = body.get('percentages', {})
        shares = {p: round(total_amount * percentages.get(p, 0) / 100, 2) for p in participants}
    elif split_type == 'exact':
        shares = body.get('exact_amounts', {})
    else:
        per_person = total_amount / len(participants)
        shares = {p: round(per_person, 2) for p in participants}
    
    # Calculate who owes what
    owes = []
    for participant, share in shares.items():
        if participant != paid_by:
            owes.append({
                'from': participant,
                'to': paid_by,
                'amount': share
            })
    
    split = {
        'split_id': str(uuid.uuid4()),
        'total_amount': total_amount,
        'description': description,
        'paid_by': paid_by,
        'participants': participants,
        'split_type': split_type,
        'shares': shares,
        'owes': owes,
        'created_at': datetime.now().isoformat(),
        'status': 'pending',
        'settlements': []
    }
    
    return json_response({
        'success': True,
        'message': 'Split created successfully',
        'data': split
    }, status_code=201)


@app.route('/api/splits/{split_id}/settle', methods=['POST'], cors=cors_config)
def settle_split_api(split_id):
    """Settle a split payment"""
    user_id = get_user_id()
    body = app.current_request.json_body or {}
    
    settlement = {
        'settlement_id': str(uuid.uuid4()),
        'split_id': split_id,
        'settled_by': body.get('settled_by', user_id),
        'amount': float(body.get('amount', 0)),
        'settled_at': datetime.now().isoformat()
    }
    
    return json_response({
        'success': True,
        'message': 'Split settled successfully',
        'data': settlement
    })


@app.route('/api/splits/balances', methods=['GET'], cors=cors_config)
def get_split_balances_api():
    """Get balance summary for splits"""
    user_id = get_user_id()
    
    # Mock balances
    balances = {
        'owed_to_me': [
            {'from': 'friend1', 'amount': 50.00, 'description': 'Dinner split'},
            {'from': 'friend2', 'amount': 50.00, 'description': 'Dinner split'}
        ],
        'i_owe': [
            {'to': 'friend1', 'amount': 22.50, 'description': 'Uber ride'}
        ],
        'summary': {
            'total_owed_to_me': 100.00,
            'total_i_owe': 22.50,
            'net_position': 77.50
        }
    }
    
    return json_response({
        'success': True,
        'data': balances
    })


# -----------------------------------------------------------------------------
# Recurring Transactions Endpoints
# -----------------------------------------------------------------------------

@app.route('/api/recurring', methods=['GET'], cors=cors_config)
def list_recurring_api():
    """List recurring transactions"""
    user_id = get_user_id()
    
    # TODO: Query from DynamoDB recurring table when implemented
    # For now, return empty list instead of mock data
    recurring = []
    
    total_recurring_expenses = sum(r['amount'] for r in recurring if r['type'] == 'expense')
    total_recurring_income = sum(r['amount'] for r in recurring if r['type'] == 'income')
    
    return json_response({
        'success': True,
        'data': {
            'recurring': recurring,
            'summary': {
                'total_recurring_expenses': total_recurring_expenses,
                'total_recurring_income': total_recurring_income,
                'net_recurring': round(total_recurring_income - total_recurring_expenses, 2)
            }
        }
    })


@app.route('/api/recurring', methods=['POST'], cors=cors_config)
def create_recurring_api():
    """Create a recurring transaction"""
    body = app.current_request.json_body
    
    if not body:
        raise BadRequestError("Request body is required")
    
    recurring = {
        'id': str(uuid.uuid4()),
        'description': body.get('description', ''),
        'amount': float(body.get('amount', 0)),
        'frequency': body.get('frequency', 'monthly'),
        'category': body.get('category', 'other'),
        'next_date': body.get('next_date', datetime.now().isoformat()[:10]),
        'type': body.get('type', 'expense'),
        'created_at': datetime.now().isoformat()
    }
    
    return json_response({
        'success': True,
        'message': 'Recurring transaction created',
        'data': recurring
    }, status_code=201)


# =============================================================================
# LAMBDA FUNCTION HANDLERS - For AgentCore Gateway (MCP Tools)
# =============================================================================

@app.lambda_function(name='transaction_manager')
def transaction_manager_lambda(event, context):
    """Lambda handler for transaction management - used by AI Agent via Gateway"""
    try:
        action = event.get('action', 'list_transactions')
        user_id = event.get('user_id', 'default_user')
        
        if action == 'add_transaction':
            transaction_id = event.get('transaction_id', str(uuid.uuid4()))
            amount = float(event.get('amount', 0))
            description = event.get('description', '')
            merchant = event.get('merchant', '')
            transaction_type = event.get('transaction_type', 'expense')
            date = event.get('date', datetime.now().isoformat())
            category = event.get('category') or classify_transaction(description, merchant)
            
            transaction = {
                'user_id': user_id,
                'transaction_id': transaction_id,
                'amount': amount,
                'description': description,
                'merchant': merchant,
                'transaction_type': transaction_type,
                'category': category,
                'date': date,
                'location': event.get('location', ''),
                'created_at': datetime.now().isoformat()
            }
            
            return json_data({'status': 'success', 'message': 'Transaction added', 'transaction': transaction})
        
        elif action == 'list_transactions':
            transactions = generate_mock_transactions(user_id, int(event.get('limit', 20)))
            
            if event.get('category'):
                transactions = [t for t in transactions if t.get('category') == event['category']]
            if event.get('transaction_type'):
                transactions = [t for t in transactions if t.get('transaction_type') == event['transaction_type']]
            
            return json_data({'status': 'success', 'transactions': transactions, 'count': len(transactions)})
        
        elif action == 'aggregate_transactions':
            transactions = generate_mock_transactions(user_id, 30)
            group_by = event.get('group_by', 'category')
            
            aggregation = defaultdict(lambda: {'total': 0, 'count': 0})
            for txn in transactions:
                if group_by == 'category':
                    key = txn.get('category', 'other')
                elif group_by == 'type':
                    key = txn.get('transaction_type', 'expense')
                else:
                    key = 'all'
                
                aggregation[key]['total'] += float(txn.get('amount', 0))
                aggregation[key]['count'] += 1
            
            result = [{'group': k, 'total': round(v['total'], 2), 'count': v['count']} for k, v in aggregation.items()]
            return json_data({'status': 'success', 'aggregation': result, 'group_by': group_by})
        
        elif action == 'get_income_summary':
            transactions = generate_mock_transactions(user_id, 30)
            income = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'income')
            expenses = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'expense')
            
            return json_data({
                'status': 'success',
                'summary': {
                    'total_income': round(income, 2),
                    'total_expenses': round(expenses, 2),
                    'net_savings': round(income - expenses, 2),
                    'savings_rate': round((income - expenses) / income * 100, 2) if income > 0 else 0
                }
            })
        
        return {'status': 'error', 'error': f'Unknown action: {action}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}


@app.lambda_function(name='category_classifier')
def category_classifier_lambda(event, context):
    """Lambda handler for category classification - used by AI Agent via Gateway"""
    try:
        action = event.get('action', 'classify')
        
        if action == 'classify':
            description = event.get('description', '')
            merchant = event.get('merchant', '')
            category = classify_transaction(description, merchant)
            
            text = f"{description} {merchant}".lower()
            matches = sum(1 for k in CATEGORY_KEYWORDS.get(category, []) if k in text)
            confidence = min(0.95, 0.5 + (matches * 0.15))
            
            return json_data({
                'status': 'success',
                'category': category,
                'confidence': round(confidence, 2)
            })
        
        elif action == 'get_categories':
            return json_data({
                'status': 'success',
                'categories': ALL_CATEGORIES
            })
        
        return {'status': 'error', 'error': f'Unknown action: {action}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}


@app.lambda_function(name='budget_manager')
def budget_manager_lambda(event, context):
    """Lambda handler for budget management - used by AI Agent via Gateway"""
    try:
        action = event.get('action', 'get_budgets')
        user_id = event.get('user_id', 'default_user')
        
        if action == 'get_budgets':
            budgets = generate_mock_budgets(user_id)
            return json_data({'status': 'success', 'budgets': budgets})
        
        elif action == 'track_spending':
            budgets = generate_mock_budgets(user_id)
            tracking = []
            
            for budget in budgets:
                spent = float(budget.get('spent', 0))
                limit = float(budget.get('amount', 0))
                percentage = (spent / limit * 100) if limit > 0 else 0
                
                status = 'on_track'
                if percentage >= 100:
                    status = 'exceeded'
                elif percentage >= 80:
                    status = 'warning'
                
                tracking.append({
                    'category': budget.get('category'),
                    'budget': limit,
                    'spent': spent,
                    'remaining': round(limit - spent, 2),
                    'percentage': round(percentage, 2),
                    'status': status
                })
            
            return json_data({'status': 'success', 'tracking': tracking})
        
        elif action == 'create_budget':
            budget = {
                'budget_id': str(uuid.uuid4()),
                'category': event.get('category', 'general'),
                'amount': float(event.get('amount', 0)),
                'period': event.get('period', 'monthly')
            }
            return json_data({'status': 'success', 'message': 'Budget created', 'budget': budget})
        
        elif action == 'adapt_budget':
            new_income = float(event.get('new_income', 0))
            old_income = float(event.get('old_income', 1))
            ratio = new_income / old_income if old_income > 0 else 1
            
            budgets = generate_mock_budgets(user_id)
            adapted = []
            for b in budgets:
                old_amount = float(b.get('amount', 0))
                new_amount = round(old_amount * ratio, 2)
                adapted.append({
                    'category': b.get('category'),
                    'old_budget': old_amount,
                    'new_budget': new_amount
                })
            
            return json_data({'status': 'success', 'adapted_budgets': adapted})
        
        return {'status': 'error', 'error': f'Unknown action: {action}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}


@app.lambda_function(name='cash_flow_forecaster')
def cash_flow_forecaster_lambda(event, context):
    """Lambda handler for cash flow forecasting - used by AI Agent via Gateway"""
    try:
        action = event.get('action', 'forecast')
        
        if action == 'forecast':
            days_ahead = int(event.get('days_ahead', 30))
            current_balance = float(event.get('current_balance', 5000))
            
            forecast = []
            running_balance = current_balance
            avg_daily_expense = 100
            
            for day in range(1, min(days_ahead + 1, 31)):
                day_of_month = (datetime.now() + timedelta(days=day)).day
                
                day_income = 3500 if day_of_month == 15 else 0
                day_expense = 1500 if day_of_month == 1 else avg_daily_expense
                
                running_balance += day_income - day_expense
                
                forecast.append({
                    'day': day,
                    'date': (datetime.now() + timedelta(days=day)).strftime('%Y-%m-%d'),
                    'income': day_income,
                    'expense': day_expense,
                    'balance': round(running_balance, 2)
                })
            
            return json_data({
                'status': 'success',
                'forecast': forecast,
                'summary': {
                    'current_balance': current_balance,
                    'final_balance': round(running_balance, 2),
                    'low_balance_warning': min(f['balance'] for f in forecast) < 500
                }
            })
        
        elif action == 'liquidity_check':
            current_balance = float(event.get('current_balance', 5000))
            upcoming_expenses = float(event.get('upcoming_expenses', 2000))
            available = current_balance - upcoming_expenses
            
            status = 'healthy' if available > 1000 else 'warning' if available > 0 else 'critical'
            
            return json_data({
                'status': 'success',
                'liquidity': {
                    'current_balance': current_balance,
                    'upcoming_expenses': upcoming_expenses,
                    'available': round(available, 2),
                    'status': status
                }
            })
        
        return {'status': 'error', 'error': f'Unknown action: {action}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}


@app.lambda_function(name='anomaly_detector')
def anomaly_detector_lambda(event, context):
    """Lambda handler for anomaly detection - used by AI Agent via Gateway"""
    try:
        action = event.get('action', 'detect')
        user_id = event.get('user_id', 'default_user')
        
        if action == 'detect':
            transactions = generate_mock_transactions(user_id, 30)
            amounts = [float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'expense']
            stats = calculate_statistics(amounts)
            
            anomalies = []
            for txn in transactions:
                if txn.get('transaction_type') != 'expense':
                    continue
                
                amount = float(txn.get('amount', 0))
                if stats['std'] > 0 and abs(amount - stats['mean']) > (2.5 * stats['std']):
                    anomalies.append({
                        'transaction_id': txn.get('transaction_id'),
                        'amount': amount,
                        'description': txn.get('description'),
                        'reason': 'unusual_amount',
                        'risk_score': 60
                    })
            
            return json_data({'status': 'success', 'anomalies': anomalies, 'count': len(anomalies)})
        
        elif action == 'analyze_transaction':
            amount = float(event.get('amount', 0))
            risk_score = 0
            flags = []
            
            if amount > 5000:
                flags.append('high_amount')
                risk_score += 30
            if amount >= 500 and amount % 100 == 0:
                flags.append('round_amount')
                risk_score += 10
            
            return json_data({
                'status': 'success',
                'analysis': {
                    'amount': amount,
                    'risk_score': min(risk_score, 100),
                    'flags': flags,
                    'recommendation': 'review' if risk_score > 30 else 'proceed'
                }
            })
        
        return {'status': 'error', 'error': f'Unknown action: {action}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}


@app.lambda_function(name='impact_analyzer')
def impact_analyzer_lambda(event, context):
    """Lambda handler for impact analysis - used by AI Agent via Gateway"""
    try:
        action = event.get('action', 'analyze_impact')
        
        if action == 'analyze_impact' or action == 'simulate_purchase':
            amount = float(event.get('amount', 0))
            current_balance = float(event.get('current_balance', 5000))
            transaction_type = event.get('transaction_type', 'expense')
            
            if transaction_type == 'expense':
                new_balance = current_balance - amount
            else:
                new_balance = current_balance + amount
            
            warnings = []
            if new_balance < 500:
                warnings.append('Balance will drop below $500')
            if amount > current_balance * 0.2:
                warnings.append(f'Large transaction: {amount/current_balance*100:.1f}% of balance')
            
            return json_data({
                'status': 'success',
                'impact': {
                    'before': current_balance,
                    'after': round(new_balance, 2),
                    'change': round(new_balance - current_balance, 2),
                    'warnings': warnings,
                    'can_afford': new_balance > 0,
                    'recommendation': 'proceed' if not warnings else 'caution'
                }
            })
        
        return {'status': 'error', 'error': f'Unknown action: {action}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}


@app.lambda_function(name='split_pay_manager')
def split_pay_manager_lambda(event, context):
    """Lambda handler for split payments - used by AI Agent via Gateway"""
    try:
        action = event.get('action', 'create_split')
        user_id = event.get('user_id', 'default_user')
        
        if action == 'create_split':
            total_amount = float(event.get('total_amount', 0))
            participants = event.get('participants', [user_id])
            description = event.get('description', '')
            paid_by = event.get('paid_by', user_id)
            
            per_person = total_amount / len(participants)
            shares = {p: round(per_person, 2) for p in participants}
            
            owes = [{'from': p, 'to': paid_by, 'amount': shares[p]} for p in participants if p != paid_by]
            
            return json_data({
                'status': 'success',
                'split': {
                    'split_id': str(uuid.uuid4()),
                    'total_amount': total_amount,
                    'description': description,
                    'participants': participants,
                    'shares': shares,
                    'owes': owes
                }
            })
        
        elif action == 'get_owed':
            return json_data({
                'status': 'success',
                'owed_to_me': [{'from': 'friend1', 'amount': 50.00}],
                'i_owe': [{'to': 'friend2', 'amount': 22.50}],
                'summary': {'net_position': 27.50}
            })
        
        return {'status': 'error', 'error': f'Unknown action: {action}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}


@app.lambda_function(name='insights_generator')
def insights_generator_lambda(event, context):
    """Lambda handler for financial insights - used by AI Agent via Gateway"""
    try:
        action = event.get('action', 'generate_insights')
        user_id = event.get('user_id', 'default_user')
        
        if action == 'generate_insights':
            transactions = generate_mock_transactions(user_id, 30)
            budgets = generate_mock_budgets(user_id)
            
            income = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'income')
            expenses = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'expense')
            savings_rate = ((income - expenses) / income * 100) if income > 0 else 0
            
            insights = []
            
            if savings_rate < 10:
                insights.append({
                    'type': 'warning',
                    'title': 'Low Savings Rate',
                    'message': f'Your savings rate is {savings_rate:.1f}%. Consider reducing expenses.'
                })
            
            for budget in budgets:
                if float(budget.get('spent', 0)) > float(budget.get('amount', 0)):
                    insights.append({
                        'type': 'alert',
                        'title': f'{budget["category"].title()} Budget Exceeded',
                        'message': f'You\'ve exceeded your {budget["category"]} budget'
                    })
            
            health_score = 70
            if savings_rate >= 20:
                health_score += 15
            elif savings_rate < 0:
                health_score -= 20
            
            return json_data({
                'status': 'success',
                'insights': insights,
                'health_score': max(0, min(100, health_score)),
                'summary': {
                    'income': round(income, 2),
                    'expenses': round(expenses, 2),
                    'savings_rate': round(savings_rate, 2)
                }
            })
        
        elif action == 'overspending_check':
            budgets = generate_mock_budgets(user_id)
            alerts = []
            
            for budget in budgets:
                spent = float(budget.get('spent', 0))
                limit = float(budget.get('amount', 0))
                percentage = (spent / limit * 100) if limit > 0 else 0
                
                if percentage > 100:
                    alerts.append({
                        'category': budget.get('category'),
                        'severity': 'critical',
                        'overspent_by': round(spent - limit, 2)
                    })
                elif percentage > 80:
                    alerts.append({
                        'category': budget.get('category'),
                        'severity': 'warning',
                        'remaining': round(limit - spent, 2)
                    })
            
            return json_data({'status': 'success', 'alerts': alerts})
        
        elif action == 'income_vs_expense':
            months = int(event.get('months', 6))
            data = []
            
            for i in range(months):
                month_date = datetime.now() - timedelta(days=30*i)
                income = 4500 + (i * 50)
                expenses = 3200 + (i * 30)
                
                data.append({
                    'month': month_date.strftime('%B %Y'),
                    'income': round(income, 2),
                    'expenses': round(expenses, 2),
                    'savings': round(income - expenses, 2)
                })
            
            data.reverse()
            return json_data({'status': 'success', 'data': data})
        
        return {'status': 'error', 'error': f'Unknown action: {action}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}
