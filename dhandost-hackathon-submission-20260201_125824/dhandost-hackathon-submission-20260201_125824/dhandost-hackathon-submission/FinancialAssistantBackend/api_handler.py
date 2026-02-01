"""
Standalone Lambda Handler for Financial Assistant API
No external dependencies - runs on AWS Lambda
"""

import json
import uuid
import re
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict
from typing import Optional, Dict, List, Any
import os

# DynamoDB setup (optional - will use mock data if not available)
try:
    import boto3
    dynamodb = boto3.resource('dynamodb')
    HAS_DYNAMODB = True
except:
    HAS_DYNAMODB = False
    dynamodb = None

# Table names
TRANSACTIONS_TABLE = os.environ.get('TRANSACTIONS_TABLE', 'financial_assistant_transactions')
BUDGETS_TABLE = os.environ.get('BUDGETS_TABLE', 'financial_assistant_budgets')

# Category classification keywords
CATEGORY_KEYWORDS = {
    'groceries': ['grocery', 'supermarket', 'walmart', 'costco', 'whole foods', 'trader joe', 'aldi', 'kroger', 'safeway', 'food', 'market'],
    'dining': ['restaurant', 'cafe', 'coffee', 'starbucks', 'mcdonalds', 'burger', 'pizza', 'sushi', 'doordash', 'uber eats', 'grubhub', 'dining'],
    'transportation': ['uber', 'lyft', 'gas', 'fuel', 'parking', 'toll', 'transit', 'metro', 'bus', 'train', 'airline', 'flight'],
    'utilities': ['electric', 'water', 'gas bill', 'internet', 'phone', 'mobile', 'utility', 'power', 'energy'],
    'entertainment': ['netflix', 'spotify', 'hulu', 'disney', 'movie', 'theater', 'concert', 'gaming', 'playstation', 'xbox', 'steam'],
    'shopping': ['amazon', 'target', 'mall', 'clothing', 'fashion', 'shoes', 'electronics', 'best buy', 'apple store'],
    'healthcare': ['pharmacy', 'doctor', 'hospital', 'medical', 'dental', 'vision', 'health', 'medicine', 'cvs', 'walgreens'],
    'housing': ['rent', 'mortgage', 'home', 'apartment', 'property', 'maintenance', 'repair'],
    'income': ['salary', 'paycheck', 'deposit', 'refund', 'dividend', 'interest', 'bonus', 'commission', 'freelance'],
    'other': []
}
ALL_CATEGORIES = list(CATEGORY_KEYWORDS.keys())


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def cors_headers():
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type,Authorization,X-User-Id,X-Id-Token",
        "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
        "Content-Type": "application/json"
    }


def response(body, status_code=200):
    return {
        "statusCode": status_code,
        "headers": cors_headers(),
        "body": json.dumps(body, cls=DecimalEncoder)
    }


def get_user_id(event):
    headers = {k.lower(): v for k, v in (event.get('headers') or {}).items()}
    return headers.get('x-user-id', 'default_user')


def classify_transaction(description: str, merchant: str = "") -> str:
    text = f"{description} {merchant}".lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if category == 'other':
            continue
        for keyword in keywords:
            if keyword in text:
                return category
    return 'other'


def generate_mock_transactions(user_id: str, count: int = 30) -> List[dict]:
    categories = ['groceries', 'dining', 'transportation', 'utilities', 'entertainment', 'shopping', 'healthcare', 'income']
    merchants = {
        'groceries': ['Whole Foods', "Trader Joe's", 'Costco', 'Safeway'],
        'dining': ['Starbucks', 'Chipotle', 'Olive Garden', 'Local Cafe'],
        'transportation': ['Uber', 'Shell', 'Chevron', 'Metro'],
        'utilities': ['Electric Co', 'Water Utility', 'Internet Provider'],
        'entertainment': ['Netflix', 'Spotify', 'AMC Theaters'],
        'shopping': ['Amazon', 'Target', 'Best Buy'],
        'healthcare': ['CVS Pharmacy', 'Kaiser'],
        'income': ['Employer Inc', 'Freelance Client']
    }
    
    transactions = []
    base_date = datetime.now()
    
    for i in range(count):
        category = categories[i % len(categories)]
        is_income = category == 'income'
        merchant_list = merchants.get(category, ['General Store'])
        merchant = merchant_list[i % len(merchant_list)]
        
        txn = {
            'user_id': user_id,
            'transaction_id': str(uuid.uuid4()),
            'amount': round((3000 + (i * 200)) if is_income else (15 + (i * 8)), 2),
            'description': f"{'Payment from' if is_income else 'Purchase at'} {merchant}",
            'merchant': merchant,
            'transaction_type': 'income' if is_income else 'expense',
            'category': category,
            'date': (base_date - timedelta(days=i)).isoformat(),
            'created_at': datetime.now().isoformat()
        }
        transactions.append(txn)
    
    return transactions


def generate_mock_budgets(user_id: str) -> List[dict]:
    return [
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'groceries', 'amount': 500, 'period': 'monthly', 'spent': 350, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'dining', 'amount': 200, 'period': 'monthly', 'spent': 180, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'entertainment', 'amount': 150, 'period': 'monthly', 'spent': 75, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'transportation', 'amount': 300, 'period': 'monthly', 'spent': 250, 'is_active': True},
        {'budget_id': str(uuid.uuid4()), 'user_id': user_id, 'category': 'shopping', 'amount': 400, 'period': 'monthly', 'spent': 420, 'is_active': True},
    ]


# Route handlers
def handle_root(event):
    return response({
        'service': 'Dhandost Financial Assistant API',
        'version': '1.0.0',
        'status': 'healthy'
    })


def handle_health(event):
    return response({'status': 'healthy', 'timestamp': datetime.now().isoformat()})


def handle_categories(event):
    return response({
        'success': True,
        'data': {
            'categories': ALL_CATEGORIES,
            'category_keywords': CATEGORY_KEYWORDS
        }
    })


def handle_classify(event):
    body = json.loads(event.get('body') or '{}')
    description = body.get('description', '')
    merchant = body.get('merchant', '')
    category = classify_transaction(description, merchant)
    
    return response({
        'success': True,
        'data': {
            'category': category,
            'confidence': 0.85,
            'description': description,
            'merchant': merchant
        }
    })


def handle_list_transactions(event):
    user_id = get_user_id(event)
    params = event.get('queryStringParameters') or {}
    limit = int(params.get('limit', 50))
    offset = int(params.get('offset', 0))
    
    # Try DynamoDB - return empty list for new users (no mock data)
    items = []
    try:
        if HAS_DYNAMODB:
            table = dynamodb.Table(TRANSACTIONS_TABLE)
            resp = table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id},
                ScanIndexForward=False
            )
            items = resp.get('Items', [])
    except Exception as e:
        print(f"DynamoDB error: {e}")
        items = []
    
    # Apply filters
    start_date = params.get('start_date')
    end_date = params.get('end_date')
    category = params.get('category')
    txn_type = params.get('type')
    
    if start_date:
        items = [i for i in items if i.get('date', '')[:10] >= start_date]
    if end_date:
        items = [i for i in items if i.get('date', '')[:10] <= end_date]
    if category:
        items = [i for i in items if i.get('category') == category]
    if txn_type:
        items = [i for i in items if i.get('transaction_type') == txn_type]
    
    total = len(items)
    items = items[offset:offset + limit]
    
    return response({
        'success': True,
        'data': items,
        'pagination': {
            'total': total,
            'limit': limit,
            'offset': offset,
            'has_more': offset + limit < total
        }
    })


def handle_create_transaction(event):
    user_id = get_user_id(event)
    body = json.loads(event.get('body') or '{}')
    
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
        'created_at': datetime.now().isoformat()
    }
    
    # Try to save to DynamoDB
    try:
        if HAS_DYNAMODB:
            table = dynamodb.Table(TRANSACTIONS_TABLE)
            table.put_item(Item=transaction)
    except Exception as e:
        print(f"DynamoDB error: {e}")
    
    return response({'success': True, 'data': transaction}, 201)


def handle_transaction_summary(event):
    user_id = get_user_id(event)
    
    # Get transactions - return zeros for new users
    items = []
    try:
        if HAS_DYNAMODB:
            table = dynamodb.Table(TRANSACTIONS_TABLE)
            resp = table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            items = resp.get('Items', [])
    except Exception as e:
        print(f"DynamoDB error: {e}")
        items = []
    
    total_income = sum(float(t.get('amount', 0)) for t in items if t.get('transaction_type') == 'income')
    total_expenses = sum(float(t.get('amount', 0)) for t in items if t.get('transaction_type') == 'expense')
    net_savings = total_income - total_expenses
    savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0
    
    return response({
        'success': True,
        'data': {
            'total_income': round(total_income, 2),
            'total_expenses': round(total_expenses, 2),
            'net_savings': round(net_savings, 2),
            'savings_rate': round(savings_rate, 2),
            'expense_to_income_ratio': round((total_expenses / total_income * 100) if total_income > 0 else 0, 2),
            'transaction_count': len(items)
        }
    })


def handle_transaction_aggregate(event):
    user_id = get_user_id(event)
    params = event.get('queryStringParameters') or {}
    group_by = params.get('group_by', 'category')
    
    # Return empty data for new users
    items = []
    try:
        if HAS_DYNAMODB:
            table = dynamodb.Table(TRANSACTIONS_TABLE)
            resp = table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            items = resp.get('Items', [])
    except Exception as e:
        print(f"DynamoDB error: {e}")
        items = []
    
    # Only expenses for aggregation
    expenses = [t for t in items if t.get('transaction_type') == 'expense']
    
    aggregated = defaultdict(lambda: {'total': 0, 'count': 0})
    for t in expenses:
        key = t.get(group_by, 'other')
        aggregated[key]['total'] += float(t.get('amount', 0))
        aggregated[key]['count'] += 1
    
    result = [
        {
            'group': k,
            'total': round(v['total'], 2),
            'count': v['count'],
            'average': round(v['total'] / v['count'], 2) if v['count'] > 0 else 0
        }
        for k, v in aggregated.items()
    ]
    
    return response({'success': True, 'data': sorted(result, key=lambda x: x['total'], reverse=True)})


def handle_list_budgets(event):
    user_id = get_user_id(event)
    
    # Return empty list for new users
    items = []
    try:
        if HAS_DYNAMODB:
            table = dynamodb.Table(BUDGETS_TABLE)
            resp = table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            items = resp.get('Items', [])
    except Exception as e:
        print(f"DynamoDB error: {e}")
        items = []
    
    return response({'success': True, 'data': items})


def handle_create_budget(event):
    user_id = get_user_id(event)
    body = json.loads(event.get('body') or '{}')
    
    budget = {
        'user_id': user_id,
        'budget_id': str(uuid.uuid4()),
        'category': body.get('category', 'other'),
        'amount': Decimal(str(body.get('amount', 0))),
        'period': body.get('period', 'monthly'),
        'spent': Decimal('0'),
        'is_active': True,
        'created_at': datetime.now().isoformat()
    }
    
    try:
        if HAS_DYNAMODB:
            table = dynamodb.Table(BUDGETS_TABLE)
            table.put_item(Item=budget)
    except Exception as e:
        print(f"DynamoDB error: {e}")
    
    return response({'success': True, 'data': budget}, 201)


def handle_budget_tracking(event):
    user_id = get_user_id(event)
    
    # Get real budgets from DynamoDB
    budgets = []
    try:
        if HAS_DYNAMODB:
            table = dynamodb.Table(BUDGETS_TABLE)
            resp = table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            budgets = resp.get('Items', [])
    except Exception as e:
        print(f"DynamoDB error: {e}")
        budgets = []
    
    tracking = []
    for b in budgets:
        spent = float(b.get('spent', 0))
        amount = float(b.get('amount', 1))
        pct = (spent / amount * 100) if amount > 0 else 0
        
        if pct >= 100:
            status = 'exceeded'
        elif pct >= 80:
            status = 'warning'
        elif pct >= 50:
            status = 'moderate'
        else:
            status = 'on_track'
        
        tracking.append({
            'budget_id': b['budget_id'],
            'category': b['category'],
            'budget': amount,
            'spent': spent,
            'remaining': amount - spent,
            'percentage': round(pct, 2),
            'status': status,
            'period': b.get('period', 'monthly')
        })
    
    total_budget = sum(t['budget'] for t in tracking) if tracking else 0
    total_spent = sum(t['spent'] for t in tracking) if tracking else 0
    
    return response({
        'success': True,
        'data': {
            'tracking': tracking,
            'summary': {
                'total_budget': total_budget,
                'total_spent': total_spent,
                'total_remaining': total_budget - total_spent,
                'overall_percentage': round((total_spent / total_budget * 100) if total_budget > 0 else 0, 2)
            }
        }
    })


def handle_insights(event):
    user_id = get_user_id(event)
    
    # Get real data from DynamoDB
    transactions = []
    budgets = []
    try:
        if HAS_DYNAMODB:
            txn_table = dynamodb.Table(TRANSACTIONS_TABLE)
            txn_resp = txn_table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            transactions = txn_resp.get('Items', [])
            
            budget_table = dynamodb.Table(BUDGETS_TABLE)
            budget_resp = budget_table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            budgets = budget_resp.get('Items', [])
    except Exception as e:
        print(f"DynamoDB error: {e}")
    
    # Calculate real summary
    total_income = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'income')
    total_expenses = sum(float(t.get('amount', 0)) for t in transactions if t.get('transaction_type') == 'expense')
    net_savings = total_income - total_expenses
    savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0
    
    # Generate insights based on real data
    insights = []
    
    # For new users with no data
    if not transactions and not budgets:
        insights.append({
            'id': '1',
            'type': 'info',
            'category': 'getting_started',
            'title': 'Welcome to Dhandost!',
            'message': 'Start by adding your first transaction to track your finances.',
            'priority': 'high'
        })
    else:
        # Generate real insights based on data
        if savings_rate >= 20:
            insights.append({
                'id': '1', 'type': 'positive', 'category': 'savings',
                'title': 'Great Savings Rate!',
                'message': f'Your savings rate of {savings_rate:.1f}% is excellent!',
                'priority': 'low'
            })
        elif savings_rate < 10 and total_income > 0:
            insights.append({
                'id': '2', 'type': 'warning', 'category': 'savings',
                'title': 'Low Savings Rate',
                'message': f'Your savings rate is {savings_rate:.1f}%. Consider reducing expenses.',
                'priority': 'medium'
            })
    
    # Calculate health score (0-100)
    health_score = 50  # Base score
    if transactions:
        if savings_rate >= 20:
            health_score += 30
        elif savings_rate >= 10:
            health_score += 15
        if len(budgets) > 0:
            health_score += 20
    
    return response({
        'success': True,
        'data': {
            'insights': insights,
            'health_score': min(health_score, 100),
            'summary': {
                'total_income': round(total_income, 2),
                'total_expenses': round(total_expenses, 2),
                'net_savings': round(net_savings, 2),
                'savings_rate': round(savings_rate, 2),
                'budgets_exceeded': 0,
                'total_budgets': len(budgets)
            }
        }
    })


def handle_forecast(event):
    params = event.get('queryStringParameters') or {}
    days = int(params.get('days', 30))
    current_balance = float(params.get('current_balance', 5000))
    
    forecast = []
    balance = current_balance
    now = datetime.now()
    
    for i in range(1, days + 1):
        date = now + timedelta(days=i)
        day_of_month = date.day
        
        income = 4500 if day_of_month == 15 else 0
        expense = 1500 if day_of_month == 1 else (80 + (i % 40))
        balance += income - expense
        
        forecast.append({
            'date': date.strftime('%Y-%m-%d'),
            'day': i,
            'projected_income': income,
            'projected_expense': expense,
            'net_change': income - expense,
            'projected_balance': round(balance, 2)
        })
    
    return response({
        'success': True,
        'data': {
            'forecast': forecast,
            'summary': {
                'current_balance': current_balance,
                'projected_final_balance': forecast[-1]['projected_balance'],
                'total_projected_income': sum(f['projected_income'] for f in forecast),
                'total_projected_expense': sum(f['projected_expense'] for f in forecast),
                'net_change': sum(f['net_change'] for f in forecast),
                'minimum_balance': min(f['projected_balance'] for f in forecast),
                'low_balance_warning': min(f['projected_balance'] for f in forecast) < 500
            }
        }
    })


def handle_income_expense(event):
    user_id = get_user_id(event)
    
    # Get real transactions
    transactions = []
    try:
        if HAS_DYNAMODB:
            table = dynamodb.Table(TRANSACTIONS_TABLE)
            resp = table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            transactions = resp.get('Items', [])
    except Exception as e:
        print(f"DynamoDB error: {e}")
    
    # Group by month
    monthly_data = defaultdict(lambda: {'income': 0, 'expenses': 0})
    for t in transactions:
        date_str = t.get('date', '')[:7]  # YYYY-MM
        amount = float(t.get('amount', 0))
        if t.get('transaction_type') == 'income':
            monthly_data[date_str]['income'] += amount
        else:
            monthly_data[date_str]['expenses'] += amount
    
    # Format for response
    result = []
    for month, data in sorted(monthly_data.items()):
        result.append({
            'month': month,
            'income': round(data['income'], 2),
            'expenses': round(data['expenses'], 2),
            'savings': round(data['income'] - data['expenses'], 2)
        })
    
    total_income = sum(d['income'] for d in result)
    total_expenses = sum(d['expenses'] for d in result)
    
    return response({
        'success': True,
        'data': {
            'monthly_data': result[-6:] if result else [],  # Last 6 months
            'totals': {
                'total_income': round(total_income, 2),
                'total_expenses': round(total_expenses, 2),
                'total_savings': round(total_income - total_expenses, 2)
            }
        }
    })


def handle_splits(event):
    return response({
        'success': True,
        'data': [
            {'split_id': '1', 'description': 'Dinner at Olive Garden', 'total_amount': 135, 'paid_by': 'me', 'participants': ['me', 'Alex', 'Jordan'], 'status': 'pending'},
            {'split_id': '2', 'description': 'Movie tickets', 'total_amount': 60, 'paid_by': 'me', 'participants': ['me', 'Jordan'], 'status': 'pending'}
        ]
    })


def handle_split_balances(event):
    return response({
        'success': True,
        'data': {
            'owed_to_me': [{'from': 'Alex', 'amount': 45}, {'from': 'Jordan', 'amount': 30}],
            'i_owe': [{'to': 'Sam', 'amount': 22.5}],
            'summary': {'total_owed_to_me': 75, 'total_i_owe': 22.5, 'net_position': 52.5}
        }
    })


# Route matching
ROUTES = {
    ('GET', '/'): handle_root,
    ('GET', '/health'): handle_health,
    ('GET', '/api/categories'): handle_categories,
    ('POST', '/api/categories/classify'): handle_classify,
    ('GET', '/api/transactions'): handle_list_transactions,
    ('POST', '/api/transactions'): handle_create_transaction,
    ('GET', '/api/transactions/summary'): handle_transaction_summary,
    ('GET', '/api/transactions/aggregate'): handle_transaction_aggregate,
    ('GET', '/api/budgets'): handle_list_budgets,
    ('POST', '/api/budgets'): handle_create_budget,
    ('GET', '/api/budgets/tracking'): handle_budget_tracking,
    ('GET', '/api/insights'): handle_insights,
    ('GET', '/api/forecast/cashflow'): handle_forecast,
    ('GET', '/api/analysis/income-expense'): handle_income_expense,
    ('GET', '/api/splits'): handle_splits,
    ('GET', '/api/splits/balances'): handle_split_balances,
}


# Agent proxy configuration
AGENT_RUNTIME_ARN = os.environ.get(
    'AGENT_RUNTIME_ARN', 
    'arn:aws:bedrock-agentcore:us-west-2:508591324954:runtime/dhandost_Agent-J2bLT33eKD'
)


def handle_agent_invoke(event):
    """
    Proxy endpoint to invoke the DhanDost agent.
    This solves CORS issues by proxying through the backend API.
    """
    import boto3
    
    user_id = get_user_id(event)
    body = json.loads(event.get('body', '{}'))
    prompt = body.get('prompt', '')
    session_id = body.get('session_id', str(uuid.uuid4()))
    access_token = body.get('access_token', '')
    
    # Build payload for agent
    payload = json.dumps({
        'prompt': prompt,
        'user_id': user_id,
        'session_id': session_id,
        'access_token': access_token
    }).encode()
    
    try:
        # Initialize AgentCore client
        agent_client = boto3.client('bedrock-agentcore', region_name='us-west-2')
        
        # Invoke the agent
        response_data = agent_client.invoke_agent_runtime(
            agentRuntimeArn=AGENT_RUNTIME_ARN,
            runtimeSessionId=f"{user_id}:{session_id}",
            payload=payload
        )
        
        # Process streaming response
        content_type = response_data.get('contentType', '')
        content_parts = []
        
        if 'text/event-stream' in content_type:
            # Handle streaming response
            for line in response_data['response'].iter_lines(chunk_size=10):
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        content_parts.append(line_str[6:])
                    else:
                        content_parts.append(line_str)
        elif content_type == 'application/json':
            # Handle JSON response
            for chunk in response_data.get('response', []):
                content_parts.append(chunk.decode('utf-8'))
        else:
            # Raw response
            for chunk in response_data.get('response', []):
                if isinstance(chunk, bytes):
                    content_parts.append(chunk.decode('utf-8'))
                else:
                    content_parts.append(str(chunk))
        
        result = ''.join(content_parts)
        
        return response({
            'success': True,
            'response': result,
            'session_id': session_id,
            'user_id': user_id
        })
        
    except Exception as e:
        print(f"Agent invocation error: {e}")
        return response({
            'success': False,
            'error': str(e),
            'session_id': session_id,
            'user_id': user_id
        }, 500)


# Add agent proxy route
ROUTES[('POST', '/api/agent/invoke')] = handle_agent_invoke


def handle_fi_money_status(event):
    """Get Fi Money authentication status for a user"""
    try:
        user_id = event.get('queryStringParameters', {}).get('user_id')
        if not user_id:
            return response({'error': 'user_id is required'}, 400)
        
        # Check if user has Fi Money session in DynamoDB
        if HAS_DYNAMODB:
            table = dynamodb.Table('fi-money-sessions')
            result = table.get_item(Key={'user_id': user_id})
            
            if 'Item' in result:
                # User has a session
                created_at = int(result['Item'].get('created_at', 0))
                ttl = int(result['Item'].get('ttl', 0))
                current_time = int(datetime.now().timestamp())
                
                if current_time < ttl:
                    # Session is still valid
                    return response({
                        'success': True,
                        'data': {
                            'authenticated': True,
                            'connected': True,  # Keep for backward compatibility
                            'expiresAt': ttl * 1000  # Convert to milliseconds for frontend
                        }
                    })
        
        # No session or session expired
        return response({
            'success': True,
            'data': {
                'authenticated': False,
                'connected': False,  # Keep for backward compatibility
                'expiresAt': None
            }
        })
        
    except Exception as e:
        print(f"Error getting Fi Money status: {e}")
        return response({'error': str(e)}, 500)


def handle_fi_money_confirm(event):
    """Confirm Fi Money authentication and store session"""
    try:
        body = json.loads(event.get('body', '{}'))
        user_id = body.get('user_id')
        session_id = body.get('session_id')
        # Accept both login_url (new) and fi_money_url (old) for backward compatibility
        fi_money_url = body.get('login_url') or body.get('fi_money_url')
        
        print(f"Fi Money confirm request - user_id: {user_id}, session_id: {session_id}, url: {fi_money_url}")
        
        if not all([user_id, session_id, fi_money_url]):
            missing = []
            if not user_id: missing.append('user_id')
            if not session_id: missing.append('session_id')
            if not fi_money_url: missing.append('login_url')
            error_msg = f'Missing required fields: {", ".join(missing)}'
            print(f"Error: {error_msg}")
            return response({'error': error_msg}, 400)
        
        # Extract token from Fi Money URL
        # URL format: https://fi.money/...?token=mcp-session-abc123...
        import re
        import urllib.parse
        
        token_match = re.search(r'token=([^&\s)]+)', fi_money_url)
        
        if not token_match:
            print(f"Error: Could not extract token from URL: {fi_money_url}")
            return response({'error': f'Could not extract token from Fi Money URL. URL received: {fi_money_url[:100]}...'}, 400)
        
        fi_session_token = token_match.group(1)
        # URL decode the token
        fi_session_token = urllib.parse.unquote(fi_session_token)
        print(f"Extracted token: {fi_session_token[:50]}...")
        
        # Store in DynamoDB
        if HAS_DYNAMODB:
            table = dynamodb.Table('fi-money-sessions')
            
            # TTL: 30 minutes from now
            ttl = int(datetime.now().timestamp()) + 1800
            
            table.put_item(
                Item={
                    'user_id': user_id,
                    'session_id': session_id,
                    'fi_money_session_id': fi_session_token,  # Store the token
                    'ttl': ttl,
                    'created_at': int(datetime.now().timestamp())
                }
            )
            
            print(f"Successfully stored Fi Money session for user {user_id}, expires at {ttl}")
            
            return response({
                'success': True,
                'data': {
                    'success': True,
                    'expiresAt': ttl * 1000  # Convert to milliseconds
                },
                'message': 'Fi Money session stored successfully'
            })
        else:
            print("Error: DynamoDB not available")
            return response({'error': 'DynamoDB not available'}, 500)
            
    except Exception as e:
        print(f"Error confirming Fi Money login: {e}")
        import traceback
        traceback.print_exc()
        return response({'error': str(e)}, 500)


# Add Fi Money routes
ROUTES[('GET', '/api/fi-money-status')] = handle_fi_money_status
ROUTES[('POST', '/api/fi-money-confirm')] = handle_fi_money_confirm


def lambda_handler(event, context):
    """Main Lambda handler"""
    print(f"Event: {json.dumps(event)}")
    
    method = event.get('httpMethod', 'GET')
    path = event.get('path', '/')
    
    # Handle CORS preflight
    if method == 'OPTIONS':
        return response({'status': 'ok'})
    
    # Find handler
    handler = ROUTES.get((method, path))
    
    if handler:
        try:
            return handler(event)
        except Exception as e:
            print(f"Error: {e}")
            return response({'error': str(e)}, 500)
    
    # Not found
    return response({'error': f'Route not found: {method} {path}'}, 404)
