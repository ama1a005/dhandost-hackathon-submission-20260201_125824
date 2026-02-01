"""
Standalone Lambda handler for Financial Assistant API
Does not depend on Chalice - pure Lambda implementation
"""

import json
import os
import boto3
from datetime import datetime, timedelta
from decimal import Decimal
import uuid
from collections import defaultdict

# DynamoDB setup
dynamodb = boto3.resource('dynamodb', region_name=os.environ.get('AWS_REGION', 'us-west-2'))

# Table names from environment
TRANSACTIONS_TABLE = os.environ.get('TRANSACTIONS_TABLE', 'dhandost_transactions')
BUDGETS_TABLE = os.environ.get('BUDGETS_TABLE', 'dhandost_budgets')
USERS_TABLE = os.environ.get('USERS_TABLE', 'dhandost_users')
SPLIT_TRANSACTIONS_TABLE = os.environ.get('SPLIT_TRANSACTIONS_TABLE', 'dhandost_splits')
USER_PROFILES_TABLE = os.environ.get('USER_PROFILES_TABLE', 'dhandost_user_profiles')
CHAT_SESSIONS_TABLE = os.environ.get('CHAT_SESSIONS_TABLE', 'dhandost_chat_sessions')
CHAT_MESSAGES_TABLE = os.environ.get('CHAT_MESSAGES_TABLE', 'dhandost_chat_messages')

# Check if DynamoDB is available
HAS_DYNAMODB = True

# Helper function for API responses
def response(body, status_code=200):
    """Create a standardized API response"""
    return {
        'statusCode': status_code,
        'body': json.dumps(body, cls=DecimalEncoder),
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-User-Id,X-Id-Token'
        }
    }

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

ALL_CATEGORIES = list(CATEGORY_KEYWORDS.keys())

class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder for Decimal types"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

def get_user_id(event):
    """Extract user ID from request headers for multi-tenant data isolation"""
    # Priority: JWT claims from Cognito authorizer > X-User-Id header > default
    
    # Check for JWT sub claim from API Gateway Cognito authorizer
    request_context = event.get('requestContext', {})
    authorizer = request_context.get('authorizer', {})
    
    # Cognito authorizer puts claims here
    if authorizer.get('claims', {}).get('sub'):
        return authorizer['claims']['sub']
    
    # Fallback to headers (for testing/development)
    headers = event.get('headers', {})
    for key, value in headers.items():
        if key.lower() == 'x-user-id' and value:
            return value
    
    return 'default_user'

def classify_transaction(description, merchant=""):
    """Classify a transaction into a category based on description and merchant"""
    text = f"{description} {merchant}".lower()
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        if category == 'other':
            continue
        for keyword in keywords:
            if keyword in text:
                return category
    return 'other'

def generate_mock_transactions(user_id, count=20):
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
        # URL format: https://fi.money/...?token=mcp-session-abc123|signature or mcp-session-abc123%7Csignature
        import re
        import urllib.parse
        
        token_match = re.search(r'token=([^&\s)]+)', fi_money_url)
        
        if not token_match:
            print(f"Error: Could not extract token from URL: {fi_money_url}")
            return response({'error': f'Could not extract token from Fi Money URL. URL received: {fi_money_url[:100]}...'}, 400)
        
        full_token = token_match.group(1)
        # URL decode the token
        full_token = urllib.parse.unquote(full_token)
        # Extract just the session ID part (before | or %7C separator)
        fi_session_token = full_token.split('|')[0].split('%7C')[0]
        
        print(f"Extracted Fi Money session ID: {fi_session_token[:50]}...")
        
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
            return response({'error': 'DynamoDB not available'}, 500)
            
    except Exception as e:
        print(f"Error confirming Fi Money login: {e}")
        return response({'error': str(e)}, 500)


def lambda_handler(event, context):
    """Main Lambda handler for API Gateway proxy integration"""
    
    try:
        # Handle CORS preflight
        if event.get('httpMethod') == 'OPTIONS':
            return {
                'statusCode': 200,
                'headers': {
                    'Access-Control-Allow-Origin': 'https://dhandost-theta.vercel.app',
                    'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS,HEAD,PATCH',
                    'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-User-Id,X-Requested-With,X-Id-Token,X-Access-Token,Accept,Origin,Cache-Control,X-Amz-Date,X-Api-Key,X-Amz-Security-Token',
                    'Access-Control-Max-Age': '86400',
                    'Access-Control-Allow-Credentials': 'true'
                },
                'body': ''
            }
        
        # Get request details
        path = event.get('path', '/')
        method = event.get('httpMethod', 'GET')
        user_id = get_user_id(event)
        
        # Remove /api prefix if present (API Gateway stage)
        if path.startswith('/api'):
            path = path[4:] or '/'
        
        print(f"Request: {method} {path} for user {user_id}")
        
        # Route the request
        if path == '/' and method == 'GET':
            # API info
            result = {
                'service': 'Financial Assistant API',
                'version': '1.0.0',
                'status': 'healthy',
                'user_id': user_id,
                'endpoints': {
                    'transactions': '/transactions',
                    'budgets': '/budgets',
                    'categories': '/categories',
                    'insights': '/insights',
                    'forecast': '/forecast',
                    'splits': '/splits',
                    'analysis': '/analysis'
                }
            }
            
        elif path == '/health' and method == 'GET':
            # Health check
            result = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'user_id': user_id,
                'components': {
                    'api': 'healthy',
                    'database': 'mock_mode'
                }
            }
            
        elif path.startswith('/transactions') and method == 'GET':
            if path == '/transactions/summary':
                # Transaction summary from DynamoDB with month-over-month comparison
                try:
                    table = dynamodb.Table(TRANSACTIONS_TABLE)
                    response = table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    transactions = response.get('Items', [])
                    
                    # Get current month and last month date ranges
                    now = datetime.now()
                    current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                    last_month_end = current_month_start - timedelta(days=1)
                    last_month_start = last_month_end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                    
                    # Separate current month and last month transactions
                    current_month_txns = []
                    last_month_txns = []
                    all_time_txns = transactions
                    
                    for txn in transactions:
                        try:
                            txn_date = datetime.fromisoformat(txn['date'].replace('Z', '+00:00'))
                            if txn_date >= current_month_start:
                                current_month_txns.append(txn)
                            elif txn_date >= last_month_start and txn_date < current_month_start:
                                last_month_txns.append(txn)
                        except:
                            continue
                    
                    # Calculate current month totals
                    current_income = sum(float(t['amount']) for t in current_month_txns if t['transaction_type'] == 'income')
                    current_expenses = sum(float(t['amount']) for t in current_month_txns if t['transaction_type'] == 'expense')
                    
                    # Calculate last month totals
                    last_income = sum(float(t['amount']) for t in last_month_txns if t['transaction_type'] == 'income')
                    last_expenses = sum(float(t['amount']) for t in last_month_txns if t['transaction_type'] == 'expense')
                    
                    # Calculate all-time totals
                    total_income = sum(float(t['amount']) for t in all_time_txns if t['transaction_type'] == 'income')
                    total_expenses = sum(float(t['amount']) for t in all_time_txns if t['transaction_type'] == 'expense')
                    net_savings = total_income - total_expenses
                    savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0
                    
                    # Calculate month-over-month changes
                    income_change = ((current_income - last_income) / last_income * 100) if last_income > 0 else 0
                    expense_change = ((current_expenses - last_expenses) / last_expenses * 100) if last_expenses > 0 else 0
                    
                    result = {
                        'success': True,
                        'data': {
                            'total_income': round(total_income, 2),
                            'total_expenses': round(total_expenses, 2),
                            'net_savings': round(net_savings, 2),
                            'savings_rate': round(savings_rate, 2),
                            'expense_to_income_ratio': round(total_expenses / total_income * 100, 2) if total_income > 0 else 0,
                            'transaction_count': len(transactions),
                            'income_change_percent': round(income_change, 1),
                            'expense_change_percent': round(expense_change, 1),
                            'current_month': {
                                'income': round(current_income, 2),
                                'expenses': round(current_expenses, 2)
                            },
                            'last_month': {
                                'income': round(last_income, 2),
                                'expenses': round(last_expenses, 2)
                            }
                        }
                    }
                except Exception as e:
                    print(f"DynamoDB error: {e}")
                    import traceback
                    traceback.print_exc()
                    # Return empty data
                    result = {
                        'success': True,
                        'data': {
                            'total_income': 0,
                            'total_expenses': 0,
                            'net_savings': 0,
                            'savings_rate': 0,
                            'expense_to_income_ratio': 0,
                            'transaction_count': 0,
                            'income_change_percent': 0,
                            'expense_change_percent': 0,
                            'current_month': {'income': 0, 'expenses': 0},
                            'last_month': {'income': 0, 'expenses': 0}
                        }
                    }
                
            elif path == '/transactions/aggregate':
                # Transaction aggregates from DynamoDB
                query_params = event.get('queryStringParameters') or {}
                group_by = query_params.get('group_by', 'category')
                
                try:
                    table = dynamodb.Table(TRANSACTIONS_TABLE)
                    response = table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    transactions = response.get('Items', [])
                    
                    aggregated = defaultdict(lambda: {'total': 0, 'count': 0})
                    
                    for t in transactions:
                        if t['transaction_type'] == 'expense':
                            key = t.get(group_by, 'other')
                            aggregated[key]['total'] += float(t['amount'])
                            aggregated[key]['count'] += 1
                    
                    # Convert to list format
                    data = []
                    for group, stats in aggregated.items():
                        data.append({
                            'group': group,
                            'total': stats['total'],
                            'count': stats['count'],
                            'average': round(stats['total'] / stats['count'], 2) if stats['count'] > 0 else 0
                        })
                    
                    # Sort by total descending
                    data.sort(key=lambda x: x['total'], reverse=True)
                    
                    result = {
                        'success': True,
                        'data': data
                    }
                except Exception as e:
                    print(f"DynamoDB error: {e}")
                    # Fallback to mock data
                    transactions = generate_mock_transactions(user_id, 30)
                    aggregated = defaultdict(lambda: {'total': 0, 'count': 0})
                    
                    for t in transactions:
                        if t['transaction_type'] == 'expense':
                            key = t.get(group_by, 'other')
                            aggregated[key]['total'] += t['amount']
                            aggregated[key]['count'] += 1
                    
                    data = []
                    for group, stats in aggregated.items():
                        data.append({
                            'group': group,
                            'total': stats['total'],
                            'count': stats['count'],
                            'average': round(stats['total'] / stats['count'], 2) if stats['count'] > 0 else 0
                        })
                    
                    data.sort(key=lambda x: x['total'], reverse=True)
                    
                    result = {
                        'success': True,
                        'data': data
                    }
            else:
                # List transactions from DynamoDB
                query_params = event.get('queryStringParameters') or {}
                limit = int(query_params.get('limit', 50))
                
                try:
                    table = dynamodb.Table(TRANSACTIONS_TABLE)
                    response = table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id},
                        Limit=limit,
                        ScanIndexForward=False  # Most recent first
                    )
                    transactions = response.get('Items', [])
                    
                    # Convert Decimal to float for JSON serialization
                    for t in transactions:
                        if 'amount' in t:
                            t['amount'] = float(t['amount'])
                    
                    result = {
                        'success': True,
                        'data': transactions,
                        'pagination': {
                            'total': len(transactions),
                            'limit': limit,
                            'offset': 0,
                            'has_more': 'LastEvaluatedKey' in response
                        }
                    }
                except Exception as e:
                    print(f"DynamoDB error: {e}")
                    # Fallback to mock data
                    transactions = generate_mock_transactions(user_id, min(limit, 30))
                    
                    result = {
                        'success': True,
                        'data': transactions,
                        'pagination': {
                            'total': len(transactions),
                            'limit': limit,
                            'offset': 0,
                            'has_more': False
                        }
                    }
            
            
        elif path == '/transactions' and method == 'POST':
            # Create a new transaction
            try:
                body = event.get('body', '{}')
                if isinstance(body, str):
                    body = json.loads(body)
                
                # Basic validation
                if 'amount' not in body or 'description' not in body:
                    return {
                        'statusCode': 400,
                        'body': json.dumps({'error': 'Amount and Description are required'})
                    }
                
                transaction_id = str(uuid.uuid4())
                
                # Extract fields with defaults
                amount = Decimal(str(body.get('amount', 0)))
                description = body.get('description', 'Unknown Transaction')
                merchant = body.get('merchant', '')
                category = body.get('category', 'other')
                transaction_type = body.get('transaction_type', 'expense')
                date = body.get('date', datetime.now().isoformat())
                
                # Auto-classify if category is 'other' or missing and merchant/desc exists
                if category == 'other' or not category:
                    category = classify_transaction(description, merchant)
                
                transaction = {
                    'user_id': user_id,
                    'transaction_id': transaction_id,
                    'amount': amount,
                    'description': description,
                    'merchant': merchant,
                    'transaction_type': transaction_type,
                    'category': category,
                    'date': date,
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat()
                }
                
                table = dynamodb.Table(TRANSACTIONS_TABLE)
                table.put_item(Item=transaction)
                
                # Convert Decimal back to float for response
                transaction['amount'] = float(transaction['amount'])
                
                result = {
                    'success': True,
                    'data': transaction,
                    'message': 'Transaction added successfully'
                }
                
            except Exception as e:
                print(f"Error creating transaction: {e}")
                result = {'success': False, 'error': str(e)}
        
        elif path.startswith('/transactions/') and method == 'PUT':
            # Update an existing transaction
            try:
                # Extract transaction ID from path
                transaction_id = path.split('/')[-1]
                
                body = event.get('body', '{}')
                if isinstance(body, str):
                    body = json.loads(body)
                
                table = dynamodb.Table(TRANSACTIONS_TABLE)
                
                # First, check if transaction exists and belongs to user
                response = table.get_item(
                    Key={
                        'user_id': user_id,
                        'transaction_id': transaction_id
                    }
                )
                
                if 'Item' not in response:
                    result = {'success': False, 'error': 'Transaction not found'}
                else:
                    # Build update expression
                    update_expr = "SET updated_at = :updated_at"
                    expr_values = {':updated_at': datetime.now().isoformat()}
                    expr_names = {}
                    
                    # Update allowed fields
                    if 'amount' in body:
                        update_expr += ", amount = :amount"
                        expr_values[':amount'] = Decimal(str(body['amount']))
                    
                    if 'description' in body:
                        update_expr += ", description = :description"
                        expr_values[':description'] = body['description']
                    
                    if 'merchant' in body:
                        update_expr += ", merchant = :merchant"
                        expr_values[':merchant'] = body['merchant']
                    
                    if 'category' in body:
                        update_expr += ", category = :category"
                        expr_values[':category'] = body['category']
                    
                    if 'transaction_type' in body:
                        update_expr += ", transaction_type = :transaction_type"
                        expr_values[':transaction_type'] = body['transaction_type']
                    
                    if 'date' in body:
                        update_expr += ", #date = :date"
                        expr_names['#date'] = 'date'
                        expr_values[':date'] = body['date']
                    
                    # Perform update
                    update_params = {
                        'Key': {
                            'user_id': user_id,
                            'transaction_id': transaction_id
                        },
                        'UpdateExpression': update_expr,
                        'ExpressionAttributeValues': expr_values,
                        'ReturnValues': 'ALL_NEW'
                    }
                    
                    if expr_names:
                        update_params['ExpressionAttributeNames'] = expr_names
                    
                    response = table.update_item(**update_params)
                    
                    updated_transaction = response['Attributes']
                    
                    # Convert Decimal to float for response
                    if 'amount' in updated_transaction:
                        updated_transaction['amount'] = float(updated_transaction['amount'])
                    
                    result = {
                        'success': True,
                        'data': updated_transaction,
                        'message': 'Transaction updated successfully'
                    }
                
            except Exception as e:
                print(f"Error updating transaction: {e}")
                result = {'success': False, 'error': str(e)}
        
        elif path.startswith('/transactions/') and method == 'DELETE':
            # Delete a transaction
            try:
                # Extract transaction ID from path
                transaction_id = path.split('/')[-1]
                
                table = dynamodb.Table(TRANSACTIONS_TABLE)
                
                # First, check if transaction exists and belongs to user
                response = table.get_item(
                    Key={
                        'user_id': user_id,
                        'transaction_id': transaction_id
                    }
                )
                
                if 'Item' not in response:
                    result = {'success': False, 'error': 'Transaction not found'}
                else:
                    # Delete the transaction
                    table.delete_item(
                        Key={
                            'user_id': user_id,
                            'transaction_id': transaction_id
                        }
                    )
                    
                    result = {
                        'success': True,
                        'message': 'Transaction deleted successfully'
                    }
                
            except Exception as e:
                print(f"Error deleting transaction: {e}")
                result = {'success': False, 'error': str(e)}

        elif path == '/categories' and method == 'GET':
            # List categories
            result = {
                'success': True,
                'data': {
                    'categories': ALL_CATEGORIES,
                    'category_keywords': CATEGORY_KEYWORDS
                }
            }
            
        elif path.startswith('/budgets') and method == 'GET':
            if path == '/budgets/tracking':
                try:
                    # Get Budgets
                    budgets_table = dynamodb.Table(BUDGETS_TABLE)
                    budgets_response = budgets_table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    budgets_items = budgets_response.get('Items', [])
                    
                    # Get Transactions to calculate spending
                    transactions_table = dynamodb.Table(TRANSACTIONS_TABLE)
                    tx_response = transactions_table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    transactions = tx_response.get('Items', [])
                    
                    # Calculate spending per category (case-insensitive)
                    category_spending = defaultdict(float)
                    for t in transactions:
                        if t.get('transaction_type') == 'expense':
                            cat = t.get('category', 'other').lower().strip()
                            category_spending[cat] += float(t.get('amount', 0))
                            
                    tracking_data = []
                    total_budget = 0
                    total_spent = 0
                    
                    for budget in budgets_items:
                        category = budget.get('category', '')
                        cat_key = category.lower().strip()
                        
                        budget_amount = float(budget.get('amount', 0))
                        spent = category_spending.get(cat_key, 0)
                        
                        remaining = budget_amount - spent
                        percentage = (spent / budget_amount * 100) if budget_amount > 0 else 0
                        
                        status = 'on_track'
                        if percentage > 100:
                            status = 'exceeded'
                        elif percentage > 85:
                            status = 'warning'
                        elif percentage > 60:
                            status = 'moderate'
                            
                        tracking_data.append({
                            'budget_id': budget.get('budget_id'),
                            'category': category,
                            'budget': budget_amount,
                            'spent': spent,
                            'remaining': remaining,
                            'percentage': round(percentage, 2),
                            'status': status,
                            'period': budget.get('period', 'monthly')
                        })
                        
                        total_budget += budget_amount
                        total_spent += spent
                        
                    result = {
                        'success': True,
                        'data': {
                            'tracking': tracking_data,
                            'summary': {
                                'total_budget': total_budget,
                                'total_spent': total_spent,
                                'total_remaining': total_budget - total_spent,
                                'overall_percentage': round(total_spent / total_budget * 100, 2) if total_budget > 0 else 0
                            }
                        }
                    }
                except Exception as e:
                    print(f"Error in budget tracking: {e}")
                    result = {'success': False, 'error': str(e)}
                    
            else:
                # List budgets
                try:
                    table = dynamodb.Table(BUDGETS_TABLE)
                    response = table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    items = response.get('Items', [])
                    
                    # Convert decimals
                    for item in items:
                        for k, v in item.items():
                            if isinstance(v, Decimal):
                                item[k] = float(v)
                                
                    result = {
                        'success': True,
                        'data': items
                    }
                except Exception as e:
                    print(f"Error listing budgets: {e}")
                    result = {'success': False, 'error': str(e)}
                    
        elif path == '/budgets' and method == 'POST':
            # Create a new budget
            try:
                body = event.get('body', '{}')
                if isinstance(body, str):
                    body = json.loads(body)
                
                budget_id = str(uuid.uuid4())
                category = body.get('category', 'other')
                amount = Decimal(str(body.get('amount', 0)))
                period = body.get('period', 'monthly')
                
                # Check if budget already exists for this category
                table = dynamodb.Table(BUDGETS_TABLE)
                
                # Query to check existence (not perfect for high-scale but fine for user app)
                # Ideally, category should be part of PK/SK or GSI, but currently only user_id is GSI?
                # Let's just create a new one for now as per schema
                
                item = {
                    'budget_id': budget_id,
                    'user_id': user_id,
                    'category': category,
                    'amount': amount,
                    'period': period,
                    'spent': Decimal('0'),
                    'is_active': True,
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat()
                }
                
                table.put_item(Item=item)
                
                # Convert back to float for response
                item['amount'] = float(item['amount'])
                item['spent'] = float(item['spent'])
                
                result = {
                    'success': True,
                    'data': item,
                    'message': 'Budget created successfully'
                }
            except Exception as e:
                print(f"Error creating budget: {e}")
                result = {'success': False, 'error': str(e)}
            
        elif path == '/insights' and method == 'GET':
            # Financial insights using Smart Insights Engine
            try:
                # Import smart insights engine
                from smart_insights import SmartInsightsEngine
                
                # Get real transactions
                transactions_table = dynamodb.Table(TRANSACTIONS_TABLE)
                transactions_response = transactions_table.query(
                    KeyConditionExpression='user_id = :uid',
                    ExpressionAttributeValues={':uid': user_id}
                )
                transactions = transactions_response.get('Items', [])
                
                # Convert Decimal to float for processing
                for t in transactions:
                    if 'amount' in t:
                        t['amount'] = float(t['amount'])
                
                # Get real budgets
                budgets_table = dynamodb.Table(BUDGETS_TABLE)
                budgets_response = budgets_table.query(
                    KeyConditionExpression='user_id = :uid',
                    ExpressionAttributeValues={':uid': user_id}
                )
                budgets = budgets_response.get('Items', [])
                
                # Convert Decimal to float for budgets
                for b in budgets:
                    if 'amount' in b:
                        b['amount'] = float(b['amount'])
                    if 'spent' in b:
                        b['spent'] = float(b['spent'])
                
                # Use Smart Insights Engine for intelligent analysis
                insights_engine = SmartInsightsEngine()
                analysis_result = insights_engine.analyze(transactions, budgets)
                
                result = {
                    'success': True,
                    'data': {
                        'insights': analysis_result.get('insights', []),
                        'health_score': analysis_result.get('health_score', 50),
                        'summary': analysis_result.get('summary', {}),
                        'recommendations': analysis_result.get('recommendations', [])
                    }
                }
                
            except ImportError:
                # Fallback if smart_insights module not available
                print("SmartInsightsEngine not available, using basic insights")
                
                # Get transactions for basic analysis
                try:
                    transactions_table = dynamodb.Table(TRANSACTIONS_TABLE)
                    transactions_response = transactions_table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    transactions = transactions_response.get('Items', [])
                    
                    total_income = sum(float(t['amount']) for t in transactions if t.get('transaction_type') == 'income')
                    total_expenses = sum(float(t['amount']) for t in transactions if t.get('transaction_type') == 'expense')
                    net_savings = total_income - total_expenses
                    savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0
                    
                    # Analyze spending by category
                    category_spending = defaultdict(float)
                    for t in transactions:
                        if t.get('transaction_type') == 'expense':
                            category_spending[t.get('category', 'other')] += float(t['amount'])
                    
                    # Get top 3 spending categories
                    top_categories = sorted(category_spending.items(), key=lambda x: x[1], reverse=True)[:3]
                    
                    # Get budgets for comparison
                    budgets_table = dynamodb.Table(BUDGETS_TABLE)
                    budgets_response = budgets_table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    budgets = budgets_response.get('Items', [])
                    
                    # Calculate budget status
                    budgets_exceeded = 0
                    total_budgets = len(budgets)
                    budget_warnings = []
                    
                    for budget in budgets:
                        category = budget.get('category')
                        budget_amount = float(budget.get('amount', 0))
                        spent = category_spending.get(category, 0)
                        percentage = (spent / budget_amount * 100) if budget_amount > 0 else 0
                        
                        if percentage >= 100:
                            budgets_exceeded += 1
                            budget_warnings.append({
                                'category': category,
                                'spent': spent,
                                'budget': budget_amount,
                                'percentage': percentage
                            })
                        elif percentage >= 80:
                            budget_warnings.append({
                                'category': category,
                                'spent': spent,
                                'budget': budget_amount,
                                'percentage': percentage
                            })
                    
                    # Generate actionable insights
                    insights = []
                    
                    # 1. Savings rate insights
                    if savings_rate >= 30:
                        insights.append({
                            'id': 'savings_excellent', 'type': 'positive', 'category': 'savings',
                            'title': 'Outstanding Savings!',
                            'message': f'You\'re saving {savings_rate:.1f}% of your income (₹{net_savings:,.0f}). Consider investing this surplus for long-term growth.',
                            'priority': 'low',
                            'action': 'Explore investment options'
                        })
                    elif savings_rate >= 20:
                        insights.append({
                            'id': 'savings_good', 'type': 'positive', 'category': 'savings',
                            'title': 'Great Savings Rate!',
                            'message': f'Your {savings_rate:.1f}% savings rate is healthy. You\'re saving ₹{net_savings:,.0f} this month.',
                            'priority': 'low',
                            'action': 'Keep up the good work'
                        })
                    elif savings_rate >= 10:
                        insights.append({
                            'id': 'savings_moderate', 'type': 'info', 'category': 'savings',
                            'title': 'Moderate Savings',
                            'message': f'You\'re saving {savings_rate:.1f}% (₹{net_savings:,.0f}). Try to increase this to 20% by reducing discretionary spending.',
                            'priority': 'medium',
                            'action': 'Review spending categories'
                        })
                    elif savings_rate > 0:
                        insights.append({
                            'id': 'savings_low', 'type': 'warning', 'category': 'savings',
                            'title': 'Low Savings Rate',
                            'message': f'Only {savings_rate:.1f}% saved (₹{net_savings:,.0f}). Aim for at least 20% by cutting unnecessary expenses.',
                            'priority': 'high',
                            'action': 'Create a budget plan'
                        })
                    else:
                        insights.append({
                            'id': 'savings_negative', 'type': 'alert', 'category': 'savings',
                            'title': 'Spending More Than Earning',
                            'message': f'You\'re overspending by ₹{abs(net_savings):,.0f}. Immediate action needed to avoid debt.',
                            'priority': 'high',
                            'action': 'Review all expenses urgently'
                        })
                    
                    # 2. Budget insights
                    if budget_warnings:
                        for warning in budget_warnings[:2]:  # Top 2 budget warnings
                            if warning['percentage'] >= 100:
                                insights.append({
                                    'id': f'budget_exceeded_{warning["category"]}',
                                    'type': 'alert',
                                    'category': 'budget',
                                    'title': f'{warning["category"].title()} Budget Exceeded',
                                    'message': f'Spent ₹{warning["spent"]:,.0f} of ₹{warning["budget"]:,.0f} ({warning["percentage"]:.0f}%). Reduce {warning["category"]} spending immediately.',
                                    'priority': 'high',
                                    'action': f'Cut {warning["category"]} expenses'
                                })
                            else:
                                insights.append({
                                    'id': f'budget_warning_{warning["category"]}',
                                    'type': 'warning',
                                    'category': 'budget',
                                    'title': f'{warning["category"].title()} Budget Alert',
                                    'message': f'You\'ve used {warning["percentage"]:.0f}% of your {warning["category"]} budget (₹{warning["spent"]:,.0f}/₹{warning["budget"]:,.0f}).',
                                    'priority': 'medium',
                                    'action': 'Monitor spending closely'
                                })
                    
                    # 3. Top spending insights
                    if top_categories and total_expenses > 0:
                        top_cat, top_amount = top_categories[0]
                        percentage_of_expenses = (top_amount / total_expenses * 100)
                        if percentage_of_expenses > 40:
                            insights.append({
                                'id': 'spending_concentration',
                                'type': 'info',
                                'category': 'spending',
                                'title': f'High {top_cat.title()} Spending',
                                'message': f'{top_cat.title()} accounts for {percentage_of_expenses:.0f}% of your expenses (₹{top_amount:,.0f}). Look for ways to optimize.',
                                'priority': 'medium',
                                'action': f'Review {top_cat} transactions'
                            })
                    
                    # 4. Transaction count insight
                    if len(transactions) < 5 and total_income > 0:
                        insights.append({
                            'id': 'few_transactions',
                            'type': 'info',
                            'category': 'data',
                            'title': 'Limited Transaction Data',
                            'message': f'Only {len(transactions)} transactions recorded. Add more transactions for better insights and tracking.',
                            'priority': 'low',
                            'action': 'Upload bank statement or add transactions'
                        })
                    
                    # Calculate health score based on multiple factors
                    health_score = 50  # Base score
                    
                    # Savings rate component (40 points max)
                    if savings_rate >= 30:
                        health_score += 40
                    elif savings_rate >= 20:
                        health_score += 35
                    elif savings_rate >= 10:
                        health_score += 25
                    elif savings_rate >= 0:
                        health_score += 10
                    else:
                        health_score -= 20
                    
                    # Budget adherence component (30 points max)
                    if total_budgets > 0:
                        budget_adherence = (total_budgets - budgets_exceeded) / total_budgets
                        health_score += int(budget_adherence * 30)
                    
                    # Transaction regularity component (20 points max)
                    if len(transactions) >= 20:
                        health_score += 20
                    elif len(transactions) >= 10:
                        health_score += 15
                    elif len(transactions) >= 5:
                        health_score += 10
                    
                    # Cap at 100
                    health_score = min(100, max(0, health_score))
                    
                    result = {
                        'success': True,
                        'data': {
                            'insights': insights,
                            'health_score': health_score,
                            'summary': {
                                'total_income': round(total_income, 2),
                                'total_expenses': round(total_expenses, 2),
                                'net_savings': round(net_savings, 2),
                                'savings_rate': round(savings_rate, 2),
                                'budgets_exceeded': 0,
                                'total_budgets': 0
                            }
                        }
                    }
                except Exception as e2:
                    print(f"Basic insights error: {e2}")
                    result = {
                        'success': True,
                        'data': {
                            'insights': [{'id': '1', 'type': 'info', 'category': 'data', 'title': 'Welcome!', 'message': 'Add transactions to get personalized insights', 'priority': 'low'}],
                            'health_score': 50,
                            'summary': {'total_income': 0, 'total_expenses': 0, 'net_savings': 0, 'savings_rate': 0, 'budgets_exceeded': 0, 'total_budgets': 0}
                        }
                    }
                    
            except Exception as e:
                print(f"Smart insights error: {e}")
                import traceback
                traceback.print_exc()
                
                result = {
                    'success': True,
                    'data': {
                        'insights': [{'id': '1', 'type': 'info', 'category': 'data', 'title': 'Getting Started', 'message': 'Add transactions to unlock personalized insights', 'priority': 'low'}],
                        'health_score': 50,
                        'summary': {'total_income': 0, 'total_expenses': 0, 'net_savings': 0, 'savings_rate': 0, 'budgets_exceeded': 0, 'total_budgets': 0}
                    }
                }
        
        elif path == '/notifications' and method == 'GET':
            # Get real-time notifications based on user's financial data
            try:
                notifications = []
                
                # Get transactions and budgets
                table = dynamodb.Table(TRANSACTIONS_TABLE)
                response = table.query(
                    KeyConditionExpression='user_id = :uid',
                    ExpressionAttributeValues={':uid': user_id}
                )
                transactions = response.get('Items', [])
                
                # Get budgets
                budgets_table = dynamodb.Table(BUDGETS_TABLE)
                budgets_response = budgets_table.query(
                    KeyConditionExpression='user_id = :uid',
                    ExpressionAttributeValues={':uid': user_id}
                )
                budgets = budgets_response.get('Items', [])
                
                # Calculate current month stats
                now = datetime.now()
                current_month_start = datetime(now.year, now.month, 1)
                
                total_income = 0
                total_expenses = 0
                category_spending = defaultdict(float)
                recent_transactions = []
                
                for txn in transactions:
                    txn_date = datetime.fromisoformat(txn['date'].replace('Z', '+00:00'))
                    amount = float(txn['amount'])
                    
                    if txn_date >= current_month_start:
                        if txn['transaction_type'] == 'income':
                            total_income += amount
                        else:
                            total_expenses += amount
                            category = txn.get('category', 'other')
                            category_spending[category] += amount
                    
                    # Track recent transactions (last 24 hours)
                    if (now - txn_date).days == 0:
                        recent_transactions.append(txn)
                
                # Sort recent transactions by date (newest first)
                recent_transactions.sort(key=lambda x: x['date'], reverse=True)
                
                # 1. Budget alerts (high priority)
                for budget in budgets:
                    category = budget.get('category', 'other')
                    budget_amount = float(budget.get('amount', 0))
                    spent = category_spending.get(category, 0)
                    percentage = (spent / budget_amount * 100) if budget_amount > 0 else 0
                    
                    if percentage >= 100:
                        notifications.append({
                            'id': f'budget_exceeded_{category}',
                            'type': 'warning',
                            'title': 'Budget Exceeded',
                            'message': f'You\'ve exceeded your {category} budget by {percentage - 100:.0f}%',
                            'timestamp': now.isoformat(),
                            'priority': 'high'
                        })
                    elif percentage >= 80:
                        notifications.append({
                            'id': f'budget_warning_{category}',
                            'type': 'warning',
                            'title': 'Budget Alert',
                            'message': f'You\'ve used {percentage:.0f}% of your {category} budget',
                            'timestamp': now.isoformat(),
                            'priority': 'medium'
                        })
                
                # 2. Recent transaction notifications
                for txn in recent_transactions[:3]:  # Last 3 transactions
                    amount = float(txn['amount'])
                    desc = txn.get('description', 'Transaction')
                    merchant = txn.get('merchant', '')
                    
                    if txn['transaction_type'] == 'expense':
                        notifications.append({
                            'id': f'txn_{txn["transaction_id"]}',
                            'type': 'success',
                            'title': 'Transaction Added',
                            'message': f'₹{amount:,.0f} spent at {merchant or desc}',
                            'timestamp': txn['date'],
                            'priority': 'low'
                        })
                
                # 3. Savings goal progress
                net_savings = total_income - total_expenses
                if total_income > 0:
                    savings_rate = (net_savings / total_income) * 100
                    
                    if savings_rate >= 20:
                        notifications.append({
                            'id': 'savings_goal',
                            'type': 'info',
                            'title': 'Savings Goal',
                            'message': f'You\'re saving {savings_rate:.0f}% of your income! Great job!',
                            'timestamp': now.isoformat(),
                            'priority': 'low'
                        })
                    elif savings_rate < 10 and total_income > 0:
                        notifications.append({
                            'id': 'savings_low',
                            'type': 'info',
                            'title': 'Low Savings',
                            'message': f'Only {savings_rate:.0f}% saved this month. Try to increase to 20%.',
                            'timestamp': now.isoformat(),
                            'priority': 'medium'
                        })
                
                # Sort by priority and timestamp (newest first)
                priority_order = {'high': 0, 'medium': 1, 'low': 2}
                notifications.sort(key=lambda x: (priority_order.get(x['priority'], 3), x['timestamp']), reverse=True)
                
                # Limit to 10 most recent/important
                notifications = notifications[:10]
                
                result = {
                    'success': True,
                    'data': {
                        'notifications': notifications,
                        'unread_count': len([n for n in notifications if n['priority'] in ['high', 'medium']])
                    }
                }
            except Exception as e:
                print(f"Error fetching notifications: {e}")
                import traceback
                traceback.print_exc()
                result = {
                    'success': True,
                    'data': {
                        'notifications': [],
                        'unread_count': 0
                    }
                }
            
        elif path.startswith('/analysis') and method == 'GET':
            if path.startswith('/analysis/income-expense'):
                # Income vs expense visualization - REAL DATA from transactions
                query_params = event.get('queryStringParameters') or {}
                months = int(query_params.get('months', 6))
                
                try:
                    # Get all transactions for the user
                    table = dynamodb.Table(TRANSACTIONS_TABLE)
                    response = table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    transactions = response.get('Items', [])
                    
                    # Group transactions by month
                    monthly_totals = defaultdict(lambda: {'income': 0, 'expenses': 0})
                    
                    for txn in transactions:
                        txn_date = datetime.fromisoformat(txn['date'].replace('Z', '+00:00'))
                        month_key = txn_date.strftime('%Y-%m')
                        amount = float(txn['amount'])
                        
                        if txn['transaction_type'] == 'income':
                            monthly_totals[month_key]['income'] += amount
                        else:
                            monthly_totals[month_key]['expenses'] += amount
                    
                    # Generate data for the requested number of months
                    monthly_data = []
                    for i in range(months):
                        month_date = datetime.now() - timedelta(days=30 * i)
                        month_key = month_date.strftime('%Y-%m')
                        
                        income = monthly_totals[month_key]['income']
                        expenses = monthly_totals[month_key]['expenses']
                        savings = income - expenses
                        savings_rate = (savings / income * 100) if income > 0 else 0
                        
                        monthly_data.append({
                            'month': month_date.strftime('%B %Y'),
                            'month_key': month_key,
                            'income': round(income, 2),
                            'expenses': round(expenses, 2),
                            'savings': round(savings, 2),
                            'savings_rate': round(savings_rate, 2)
                        })
                    
                    monthly_data.reverse()  # Chronological order
                    
                    result = {
                        'success': True,
                        'data': {
                            'monthly_data': monthly_data,
                            'totals': {
                                'total_income': round(sum(m['income'] for m in monthly_data), 2),
                                'total_expenses': round(sum(m['expenses'] for m in monthly_data), 2),
                                'total_savings': round(sum(m['savings'] for m in monthly_data), 2),
                                'average_monthly_income': round(sum(m['income'] for m in monthly_data) / len(monthly_data), 2) if monthly_data else 0,
                                'average_monthly_expenses': round(sum(m['expenses'] for m in monthly_data) / len(monthly_data), 2) if monthly_data else 0,
                                'average_monthly_savings': round(sum(m['savings'] for m in monthly_data) / len(monthly_data), 2) if monthly_data else 0
                            }
                        }
                    }
                except Exception as e:
                    print(f"Error getting income-expense data: {e}")
                    # Return empty data instead of mock data
                    result = {
                        'success': True,
                        'data': {
                            'monthly_data': [],
                            'totals': {
                                'total_income': 0,
                                'total_expenses': 0,
                                'total_savings': 0,
                                'average_monthly_income': 0,
                                'average_monthly_expenses': 0,
                                'average_monthly_savings': 0
                            }
                        }
                    }
            else:
                result = {
                    'success': False,
                    'error': f'Analysis endpoint not found: {path}'
                }
                
        elif path.startswith('/forecast') and method == 'GET':
            if path == '/forecast/cashflow':
                # Cash flow forecast based on real data
                query_params = event.get('queryStringParameters') or {}
                days = int(query_params.get('days', 30))
                current_balance = float(query_params.get('current_balance', 5000))
                
                try:
                    # Get real transactions for pattern analysis
                    table = dynamodb.Table(TRANSACTIONS_TABLE)
                    response = table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    transactions = response.get('Items', [])
                    
                    if transactions:
                        # Calculate daily averages from real data
                        total_income = sum(float(t['amount']) for t in transactions if t['transaction_type'] == 'income')
                        total_expense = sum(float(t['amount']) for t in transactions if t['transaction_type'] == 'expense')
                        
                        # Assume data spans 30 days for daily calculation
                        days_of_data = 30
                        daily_income = total_income / days_of_data if days_of_data > 0 else 0
                        daily_expense = total_expense / days_of_data if days_of_data > 0 else 0
                    else:
                        # Default values if no data
                        daily_income = 150  # $150/day average
                        daily_expense = 50   # $50/day average
                    
                    daily_net = daily_income - daily_expense
                    
                    # Generate forecast
                    forecast = []
                    balance = current_balance
                    
                    for day in range(1, days + 1):
                        # Add some variability
                        day_income = daily_income if day % 15 == 0 else 0  # Income every 15 days
                        day_expense = daily_expense + (day % 7) * 5  # Variable daily expenses
                        
                        balance += day_income - day_expense
                        
                        forecast.append({
                            'date': (datetime.now() + timedelta(days=day)).strftime('%Y-%m-%d'),
                            'day': day,
                            'projected_income': round(day_income, 2),
                            'projected_expense': round(day_expense, 2),
                            'net_change': round(day_income - day_expense, 2),
                            'projected_balance': round(balance, 2)
                        })
                    
                    # Calculate summary
                    total_projected_income = sum(f['projected_income'] for f in forecast)
                    total_projected_expense = sum(f['projected_expense'] for f in forecast)
                    minimum_balance = min(f['projected_balance'] for f in forecast)
                    
                    result = {
                        'success': True,
                        'data': {
                            'forecast': forecast,
                            'summary': {
                                'current_balance': current_balance,
                                'projected_final_balance': forecast[-1]['projected_balance'] if forecast else current_balance,
                                'total_projected_income': total_projected_income,
                                'total_projected_expense': total_projected_expense,
                                'net_change': total_projected_income - total_projected_expense,
                                'minimum_balance': minimum_balance,
                                'low_balance_warning': minimum_balance < 500
                            }
                        }
                    }
                    
                except Exception as e:
                    print(f"DynamoDB error in forecast: {e}")
                    result = {
                        'success': False,
                        'error': 'Unable to generate forecast'
                    }
            else:
                result = {
                    'success': False,
                    'error': f'Forecast endpoint not found: {path}'
                }
                
        elif path.startswith('/recurring') and method == 'GET':
            # Recurring transactions from DynamoDB
            try:
                # For now, analyze existing transactions to identify recurring patterns
                table = dynamodb.Table(TRANSACTIONS_TABLE)
                response = table.query(
                    KeyConditionExpression='user_id = :uid',
                    ExpressionAttributeValues={':uid': user_id}
                )
                transactions = response.get('Items', [])
                
                # Identify recurring transactions by merchant/description patterns
                recurring = []
                merchant_counts = {}
                
                for t in transactions:
                    merchant = t.get('merchant', '')
                    if merchant in merchant_counts:
                        merchant_counts[merchant] += 1
                    else:
                        merchant_counts[merchant] = 1
                
                # Consider merchants with multiple transactions as potentially recurring
                recurring_id = 1
                total_recurring_income = 0
                total_recurring_expenses = 0
                
                for merchant, count in merchant_counts.items():
                    if count >= 1:  # At least 1 transaction
                        # Find the most recent transaction for this merchant
                        merchant_transactions = [t for t in transactions if t.get('merchant') == merchant]
                        if merchant_transactions:
                            latest = max(merchant_transactions, key=lambda x: x.get('date', ''))
                            amount = float(latest['amount'])
                            
                            recurring.append({
                                'id': str(recurring_id),
                                'description': latest['description'],
                                'amount': amount,
                                'frequency': 'monthly',  # Assume monthly for now
                                'category': latest['category'],
                                'next_date': '2026-02-15',  # Next month
                                'type': latest['transaction_type']
                            })
                            
                            if latest['transaction_type'] == 'income':
                                total_recurring_income += amount
                            else:
                                total_recurring_expenses += amount
                            
                            recurring_id += 1
                
                result = {
                    'success': True,
                    'data': {
                        'recurring': recurring,
                        'summary': {
                            'total_recurring_expenses': total_recurring_expenses,
                            'total_recurring_income': total_recurring_income,
                            'net_recurring': total_recurring_income - total_recurring_expenses
                        }
                    }
                }
                
            except Exception as e:
                print(f"DynamoDB error in recurring: {e}")
                # Fallback to empty data
                result = {
                    'success': True,
                    'data': {
                        'recurring': [],
                        'summary': {
                            'total_recurring_expenses': 0,
                            'total_recurring_income': 0,
                            'net_recurring': 0
                        }
                    }
                }
            
        elif path.startswith('/splits/') and '/settle' in path and method == 'POST':
            # Settle a split - mark it as settled
            try:
                # Extract split_id from path (e.g., /splits/{split_id}/settle)
                path_parts = path.split('/')
                split_id = path_parts[2] if len(path_parts) > 2 else None
                
                if not split_id:
                    result = {'success': False, 'error': 'Split ID is required'}
                else:
                    table = dynamodb.Table(SPLIT_TRANSACTIONS_TABLE)
                    
                    # Get the split first to verify it exists
                    response = table.get_item(
                        Key={
                            'user_id': user_id,
                            'split_id': split_id
                        }
                    )
                    
                    split = response.get('Item')
                    if not split:
                        result = {'success': False, 'error': 'Split not found'}
                    else:
                        # Parse request body for optional amount
                        body = event.get('body', '{}')
                        if isinstance(body, str):
                            body = json.loads(body) if body else {}
                        
                        settlement_amount = body.get('amount')
                        settlement_id = str(uuid.uuid4())
                        settlement_time = datetime.now().isoformat()
                        
                        # Calculate settlement amount with Decimal conversion for DynamoDB
                        if settlement_amount is not None:
                            amount_decimal = Decimal(str(settlement_amount))
                        else:
                            # Use total_amount from split
                            total = split.get('total_amount', 0)
                            if isinstance(total, Decimal):
                                amount_decimal = total
                            else:
                                amount_decimal = Decimal(str(total))
                        
                        # Create settlement record with Decimal for DynamoDB
                        settlement = {
                            'settlement_id': settlement_id,
                            'settled_by': user_id,
                            'settled_at': settlement_time,
                            'amount': amount_decimal
                        }
                        
                        # Update split status and add settlement
                        settlements = split.get('settlements', [])
                        settlements.append(settlement)
                        
                        table.update_item(
                            Key={
                                'user_id': user_id,
                                'split_id': split_id
                            },
                            UpdateExpression='SET #status = :status, settlements = :settlements, settled_at = :time',
                            ExpressionAttributeNames={
                                '#status': 'status'
                            },
                            ExpressionAttributeValues={
                                ':status': 'settled',
                                ':settlements': settlements,
                                ':time': settlement_time
                            }
                        )
                        
                        # Convert Decimal to float for JSON response
                        result = {
                            'success': True,
                            'message': 'Split settled successfully',
                            'data': {
                                'settlement_id': settlement_id,
                                'settled_by': user_id,
                                'settled_at': settlement_time,
                                'amount': float(amount_decimal)
                            }
                        }
                        
            except Exception as e:
                print(f"Error settling split: {e}")
                import traceback
                traceback.print_exc()
                result = {'success': False, 'error': str(e)}
        
        elif path == '/splits' and method == 'POST':
            # Create a new split (exact path match only)
            try:
                body = event.get('body', '{}')
                if isinstance(body, str):
                    body = json.loads(body)
                
                split_id = str(uuid.uuid4())
                total_amount = float(body.get('total_amount', 0))
                description = body.get('description', '')
                participants = body.get('participants', [user_id])
                paid_by = body.get('paid_by', 'Me')
                split_type = body.get('split_type', 'equal')
                
                # Replace "Me" with the actual user_id for backend storage
                # But keep the original names for display
                participants_display = participants[:]
                paid_by_display = paid_by
                
                # Map "Me" to user_id in participants list
                participants_mapped = []
                for p in participants:
                    if p == 'Me':
                        participants_mapped.append(user_id)
                    else:
                        participants_mapped.append(p)
                
                # Map "Me" to user_id in paid_by
                if paid_by == 'Me':
                    paid_by_mapped = user_id
                else:
                    paid_by_mapped = paid_by
                
                # Calculate shares based on split type
                if split_type == 'equal':
                    per_person = round(total_amount / len(participants), 2)
                    shares = {p: Decimal(str(per_person)) for p in participants_display}
                elif split_type == 'percentage':
                    percentages = body.get('percentages', {})
                    shares = {p: Decimal(str(round(total_amount * percentages.get(p, 0) / 100, 2))) for p in participants_display}
                elif split_type == 'exact':
                    exact_amounts = body.get('exact_amounts', {})
                    shares = {p: Decimal(str(amount)) for p, amount in exact_amounts.items()}
                else:
                    per_person = round(total_amount / len(participants), 2)
                    shares = {p: Decimal(str(per_person)) for p in participants_display}
                
                # Calculate who owes what (using mapped IDs)
                owes = []
                for idx, participant_display in enumerate(participants_display):
                    participant_mapped = participants_mapped[idx]
                    if participant_display != paid_by_display:
                        owes.append({
                            'from': participant_mapped,  # Use mapped ID
                            'from_display': participant_display,  # Keep display name
                            'to': paid_by_mapped,  # Use mapped ID
                            'to_display': paid_by_display,  # Keep display name
                            'amount': shares[participant_display]  # Already Decimal from shares dict
                        })
                
                split = {
                    'user_id': user_id,  # Owner of this split record
                    'split_id': split_id,
                    'total_amount': Decimal(str(total_amount)),
                    'description': description,
                    'paid_by': paid_by_mapped,  # Mapped ID
                    'paid_by_display': paid_by_display,  # Display name
                    'participants': participants_mapped,  # Mapped IDs
                    'participants_display': participants_display,  # Display names
                    'split_type': split_type,
                    'shares': shares,  # Now contains Decimal values with display names as keys
                    'owes': owes,  # Now contains Decimal values with mapped IDs
                    'created_at': datetime.now().isoformat(),
                    'status': 'pending',
                    'settlements': []
                }
                
                # Save to DynamoDB
                table = dynamodb.Table(SPLIT_TRANSACTIONS_TABLE)
                table.put_item(Item=split)
                
                # Convert Decimal to float for JSON response
                response_split = {
                    **split,
                    'total_amount': float(split['total_amount']),
                    'shares': {k: float(v) for k, v in split['shares'].items()},
                    'owes': [
                        {
                            'from': owe['from_display'],  # Return display name
                            'to': owe['to_display'],  # Return display name
                            'amount': float(owe['amount'])
                        } for owe in split['owes']
                    ],
                    'paid_by': paid_by_display,  # Return display name
                    'participants': participants_display  # Return display names
                }
                
                result = {
                    'success': True,
                    'message': 'Split created successfully',
                    'data': response_split
                }
                
            except Exception as e:
                print(f"Error creating split: {e}")
                import traceback
                traceback.print_exc()
                result = {'success': False, 'error': str(e)}
        
        elif path.startswith('/splits') and method == 'GET':
            if path == '/splits/balances':
                # Split balances from DynamoDB
                try:
                    table = dynamodb.Table(SPLIT_TRANSACTIONS_TABLE)
                    response = table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    splits = response.get('Items', [])
                    
                    owed_to_me = []
                    i_owe = []
                    total_owed_to_me = 0
                    total_i_owe = 0
                    
                    # Process splits data - calculate who owes what from pending splits
                    for split in splits:
                        if split.get('status') == 'pending':
                            # Process the 'owes' array in the split
                            for owe in split.get('owes', []):
                                try:
                                    amount = float(owe['amount']) if isinstance(owe['amount'], Decimal) else owe['amount']
                                    from_user = owe.get('from')
                                    to_user = owe.get('to')
                                    from_display = owe.get('from_display', from_user)
                                    to_display = owe.get('to_display', to_user)
                                    
                                    if to_user == user_id:
                                        # Someone owes me
                                        owed_to_me.append({
                                            'from': from_display,  # Use display name
                                            'amount': amount,
                                            'description': split.get('description', 'Split payment'),
                                            'split_id': split.get('split_id')
                                        })
                                        total_owed_to_me += amount
                                    elif from_user == user_id:
                                        # I owe someone
                                        i_owe.append({
                                            'to': to_display,  # Use display name
                                            'amount': amount,
                                            'description': split.get('description', 'Split payment'),
                                            'split_id': split.get('split_id')
                                        })
                                        total_i_owe += amount
                                except Exception as owe_error:
                                    print(f"Error processing owe entry: {owe_error}")
                                    import traceback
                                    traceback.print_exc()
                                    continue
                    
                    result = {
                        'success': True,
                        'data': {
                            'owed_to_me': owed_to_me,
                            'i_owe': i_owe,
                            'summary': {
                                'total_owed_to_me': round(total_owed_to_me, 2),
                                'total_i_owe': round(total_i_owe, 2),
                                'net_position': round(total_owed_to_me - total_i_owe, 2)
                            }
                        }
                    }
                    
                except Exception as e:
                    print(f"DynamoDB error in splits: {e}")
                    result = {
                        'success': True,
                        'data': {
                            'owed_to_me': [],
                            'i_owe': [],
                            'summary': {
                                'total_owed_to_me': 0,
                                'total_i_owe': 0,
                                'net_position': 0
                            }
                        }
                    }
            else:
                # List splits from DynamoDB
                try:
                    table = dynamodb.Table(SPLIT_TRANSACTIONS_TABLE)
                    response = table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id}
                    )
                    splits = response.get('Items', [])
                    
                    # Convert Decimal to float for JSON serialization
                    for split in splits:
                        if 'total_amount' in split:
                            split['total_amount'] = float(split['total_amount'])
                        
                        # Use display fields for the frontend
                        if 'paid_by_display' in split:
                            split['paid_by'] = split['paid_by_display']
                        if 'participants_display' in split:
                            split['participants'] = split['participants_display']
                        
                        # Convert amounts in shares to float
                        if 'shares' in split and isinstance(split['shares'], dict):
                            split['shares'] = {k: float(v) if isinstance(v, Decimal) else v 
                                             for k, v in split['shares'].items()}
                        
                        # Convert amounts in owes to float and use display names
                        if 'owes' in split and isinstance(split['owes'], list):
                            split['owes'] = [
                                {
                                    'from': owe.get('from_display', owe.get('from')),
                                    'to': owe.get('to_display', owe.get('to')),
                                    'amount': float(owe['amount']) if isinstance(owe.get('amount'), Decimal) else owe.get('amount', 0)
                                } for owe in split['owes']
                            ]
                    
                    result = {
                        'success': True,
                        'data': splits
                    }
                    
                except Exception as e:
                    print(f"DynamoDB error in splits list: {e}")
                    result = {
                        'success': True,
                        'data': []
                    }
        
        elif path == '/statements/upload' and method == 'POST':
            # Bank statement upload and processing
            try:
                from bank_statement_processor import BankStatementProcessor
                import base64
                
                # Parse request body
                body = event.get('body', '{}')
                if isinstance(body, str):
                    body = json.loads(body)
                
                file_content_b64 = body.get('file_content', '')
                file_type = body.get('file_type', 'csv')
                bank_name = body.get('bank_name')
                
                if not file_content_b64:
                    result = {
                        'success': False,
                        'error': 'No file content provided. Please upload a bank statement.'
                    }
                else:
                    # Decode file content
                    file_content = base64.b64decode(file_content_b64)
                    
                    # Process statement
                    processor = BankStatementProcessor()
                    process_result = processor.process_statement(
                        file_content=file_content,
                        file_type=file_type,
                        user_id=user_id,
                        bank_name=bank_name
                    )
                    
                    result = {
                        'success': process_result.get('success', False),
                        'data': {
                            'transactions_found': process_result.get('transactions_found', 0),
                            'transactions_saved': process_result.get('transactions_saved', 0),
                            'summary': process_result.get('summary', {}),
                            'sample_transactions': process_result.get('transactions', [])[:5]
                        },
                        'message': f"Successfully imported {process_result.get('transactions_saved', 0)} transactions from your bank statement."
                    }
                    
            except ImportError:
                print("BankStatementProcessor not available")
                result = {
                    'success': False,
                    'error': 'Bank statement processing is not available. Please try again later.'
                }
            except Exception as e:
                print(f"Statement upload error: {e}")
                import traceback
                traceback.print_exc()
                result = {
                    'success': False,
                    'error': f'Error processing statement: {str(e)}'
                }
        
        elif path == '/users/profile' and method == 'GET':
            # Get user profile from DynamoDB (new user_profiles table)
            try:
                profiles_table = dynamodb.Table(USER_PROFILES_TABLE)
                response = profiles_table.get_item(Key={'user_id': user_id})
                user_data = response.get('Item', {})
                
                if user_data:
                    # Convert Decimals to floats
                    for key, value in user_data.items():
                        if isinstance(value, Decimal):
                            user_data[key] = float(value)
                        elif isinstance(value, dict):
                            for k, v in value.items():
                                if isinstance(v, Decimal):
                                    value[k] = float(v)
                    
                    result = {
                        'success': True,
                        'data': user_data
                    }
                else:
                    # Create default profile if doesn't exist
                    default_profile = {
                        'user_id': user_id,
                        'onboarding_completed': False,
                        'onboarding_step': 0,
                        'preferences': {},
                        'created_at': datetime.now().isoformat(),
                        'updated_at': datetime.now().isoformat()
                    }
                    profiles_table.put_item(Item=default_profile)
                    result = {
                        'success': True,
                        'data': default_profile
                    }
            except Exception as e:
                print(f"Error fetching user profile: {e}")
                import traceback
                traceback.print_exc()
                result = {
                    'success': True,
                    'data': {'user_id': user_id, 'onboarding_completed': False}
                }
        
        elif path == '/users/profile' and method == 'PUT':
            # Update user profile (new user_profiles table)
            try:
                body = event.get('body', '{}')
                if isinstance(body, str):
                    body = json.loads(body)
                
                profiles_table = dynamodb.Table(USER_PROFILES_TABLE)
                
                # Build update expression dynamically
                update_parts = ["updated_at = :updated_at"]
                expr_values = {':updated_at': datetime.now().isoformat()}
                
                # Handle all possible profile fields
                field_mappings = {
                    'email': 'email',
                    'name': 'name',
                    'onboarding_completed': 'onboarding_completed',
                    'onboarding_step': 'onboarding_step',
                    'preferences': 'preferences',
                    'monthly_income': 'monthly_income',
                    'savings_goal_percentage': 'savings_goal_percentage',
                    'currency': 'currency'
                }
                
                for body_key, db_key in field_mappings.items():
                    if body_key in body:
                        placeholder = f":{body_key.replace('.', '_')}"
                        update_parts.append(f"{db_key} = {placeholder}")
                        
                        # Convert numbers to Decimal for DynamoDB
                        value = body[body_key]
                        if isinstance(value, (int, float)) and body_key in ['monthly_income', 'savings_goal_percentage']:
                            value = Decimal(str(value))
                        
                        expr_values[placeholder] = value
                
                update_expr = "SET " + ", ".join(update_parts)
                
                profiles_table.update_item(
                    Key={'user_id': user_id},
                    UpdateExpression=update_expr,
                    ExpressionAttributeValues=expr_values
                )
                
                result = {
                    'success': True,
                    'message': 'Profile updated successfully'
                }
                
            except Exception as e:
                print(f"Error updating user profile: {e}")
                import traceback
                traceback.print_exc()
                result = {
                    'success': False,
                    'error': str(e)
                }
        
        elif path.startswith('/chat') and method == 'GET':
            # Get chat sessions or messages
            if path == '/chat/sessions':
                # List all chat sessions for user
                try:
                    sessions_table = dynamodb.Table(CHAT_SESSIONS_TABLE)
                    response = sessions_table.query(
                        KeyConditionExpression='user_id = :uid',
                        ExpressionAttributeValues={':uid': user_id},
                        ScanIndexForward=False  # Most recent first
                    )
                    sessions = response.get('Items', [])
                    
                    # Convert Decimals
                    for session in sessions:
                        for key, value in session.items():
                            if isinstance(value, Decimal):
                                session[key] = int(value)
                    
                    result = {
                        'success': True,
                        'data': sessions
                    }
                except Exception as e:
                    print(f"Error fetching chat sessions: {e}")
                    result = {'success': False, 'error': str(e)}
            
            elif path.startswith('/chat/sessions/') and '/messages' in path:
                # Get messages for a specific session
                # Extract session_id from path like /chat/sessions/{session_id}/messages
                parts = path.split('/')
                if len(parts) >= 4:
                    session_id = parts[3]
                    try:
                        messages_table = dynamodb.Table(CHAT_MESSAGES_TABLE)
                        # Use GSI to query by session_id and sort by timestamp
                        response = messages_table.query(
                            IndexName='session_id-timestamp-index',
                            KeyConditionExpression='session_id = :sid',
                            ExpressionAttributeValues={':sid': session_id},
                            ScanIndexForward=True  # Chronological order by timestamp
                        )
                        messages = response.get('Items', [])
                        
                        result = {
                            'success': True,
                            'data': messages
                        }
                    except Exception as e:
                        print(f"Error fetching messages: {e}")
                        import traceback
                        traceback.print_exc()
                        result = {'success': False, 'error': str(e)}
                else:
                    result = {'success': False, 'error': 'Invalid session ID'}
            else:
                result = {'success': False, 'error': 'Invalid chat endpoint'}
        
        elif path == '/chat/sessions' and method == 'POST':
            # Create a new chat session
            try:
                body = event.get('body', '{}')
                if isinstance(body, str):
                    body = json.loads(body)
                
                session_id = str(uuid.uuid4())
                title = body.get('title', 'New Chat')
                
                sessions_table = dynamodb.Table(CHAT_SESSIONS_TABLE)
                session = {
                    'user_id': user_id,
                    'session_id': session_id,
                    'title': title,
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat(),
                    'message_count': 0
                }
                
                sessions_table.put_item(Item=session)
                
                result = {
                    'success': True,
                    'data': session
                }
            except Exception as e:
                print(f"Error creating chat session: {e}")
                result = {'success': False, 'error': str(e)}
        
        elif path.startswith('/chat/sessions/') and method == 'POST':
            # Add message to session
            # Path: /chat/sessions/{session_id}/messages
            parts = path.split('/')
            if len(parts) >= 4 and parts[4] == 'messages':
                session_id = parts[3]
                try:
                    body = event.get('body', '{}')
                    if isinstance(body, str):
                        body = json.loads(body)
                    
                    message_id = str(uuid.uuid4())
                    role = body.get('role', 'user')
                    content = body.get('content', '')
                    tool_calls = body.get('tool_calls', [])  # Array of tool call objects
                    sources = body.get('sources', [])  # Array of source objects
                    
                    messages_table = dynamodb.Table(CHAT_MESSAGES_TABLE)
                    message = {
                        'session_id': session_id,
                        'message_id': message_id,
                        'role': role,
                        'content': content,
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    # Add tool_calls if present (DynamoDB List type - L)
                    # boto3 resource automatically converts Python list to DynamoDB L type
                    if tool_calls and len(tool_calls) > 0:
                        message['tool_calls'] = tool_calls
                    
                    # Add sources if present (DynamoDB List type - L)
                    # boto3 resource automatically converts Python list to DynamoDB L type
                    if sources and len(sources) > 0:
                        message['sources'] = sources
                    
                    messages_table.put_item(Item=message)
                    
                    # Update session message count and updated_at
                    sessions_table = dynamodb.Table(CHAT_SESSIONS_TABLE)
                    sessions_table.update_item(
                        Key={'user_id': user_id, 'session_id': session_id},
                        UpdateExpression='SET message_count = message_count + :inc, updated_at = :updated',
                        ExpressionAttributeValues={
                            ':inc': 1,
                            ':updated': datetime.now().isoformat()
                        }
                    )
                    
                    result = {
                        'success': True,
                        'data': message
                    }
                except Exception as e:
                    print(f"Error adding message: {e}")
                    import traceback
                    traceback.print_exc()
                    result = {'success': False, 'error': str(e)}
            else:
                result = {'success': False, 'error': 'Invalid message endpoint'}
        
        elif path.startswith('/chat/sessions/') and method == 'DELETE':
            # Delete a chat session
            parts = path.split('/')
            if len(parts) >= 4:
                session_id = parts[3]
                try:
                    # Delete all messages first
                    messages_table = dynamodb.Table(CHAT_MESSAGES_TABLE)
                    response = messages_table.query(
                        KeyConditionExpression='session_id = :sid',
                        ExpressionAttributeValues={':sid': session_id}
                    )
                    
                    for message in response.get('Items', []):
                        messages_table.delete_item(
                            Key={
                                'session_id': session_id,
                                'message_id': message['message_id']
                            }
                        )
                    
                    # Delete session
                    sessions_table = dynamodb.Table(CHAT_SESSIONS_TABLE)
                    sessions_table.delete_item(
                        Key={'user_id': user_id, 'session_id': session_id}
                    )
                    
                    result = {
                        'success': True,
                        'message': 'Session deleted successfully'
                    }
                except Exception as e:
                    print(f"Error deleting session: {e}")
                    result = {'success': False, 'error': str(e)}
            else:
                result = {'success': False, 'error': 'Invalid session ID'}
        
        elif path == '/fi-money-status' and method == 'GET':
            # Get Fi Money authentication status
            result = handle_fi_money_status(event)
            return result
        
        elif path == '/fi-money-confirm' and method == 'POST':
            # Confirm Fi Money authentication
            result = handle_fi_money_confirm(event)
            return result
            
        else:
            # Route not found
            return {
                'statusCode': 404,
                'body': json.dumps({'error': f'Route not found: {method} {path}'}),
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': 'https://dhandost-theta.vercel.app',
                    'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS,HEAD,PATCH',
                    'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-User-Id,X-Requested-With,X-Id-Token,Accept,Origin,Cache-Control,X-Amz-Date,X-Api-Key,X-Amz-Security-Token',
                    'Access-Control-Allow-Credentials': 'true'
                }
            }
        
        # Return successful response
        return {
            'statusCode': 200,
            'body': json.dumps(result, cls=DecimalEncoder),
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS,HEAD,PATCH',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-User-Id,X-Requested-With,X-Id-Token,Accept,Origin,Cache-Control,X-Amz-Date,X-Api-Key,X-Amz-Security-Token',
                'Access-Control-Allow-Credentials': 'false'
            }
        }
        
    except Exception as e:
        print(f"Lambda handler error: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)}),
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS,HEAD,PATCH',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-User-Id,X-Requested-With,X-Id-Token,Accept,Origin,Cache-Control,X-Amz-Date,X-Api-Key,X-Amz-Security-Token',
                'Access-Control-Allow-Credentials': 'false'
            }
        }
