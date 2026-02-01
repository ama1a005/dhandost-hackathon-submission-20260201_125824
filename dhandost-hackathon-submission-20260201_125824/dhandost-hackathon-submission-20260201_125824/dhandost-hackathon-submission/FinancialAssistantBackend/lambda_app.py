"""
AWS Lambda handler for API Gateway integration
Wraps the Chalice app for direct Lambda deployment
"""

import json
import os
import sys

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

def lambda_handler(event, context):
    """
    Lambda handler for API Gateway proxy integration
    """
    try:
        # Import app here to avoid import issues
        from app import app, index, health
        
        # Handle CORS preflight
        if event.get('httpMethod') == 'OPTIONS':
            return {
                'statusCode': 200,
                'headers': {
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS',
                    'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-User-Id',
                    'Access-Control-Max-Age': '86400'
                },
                'body': ''
            }
        
        # Route the request
        path = event.get('path', '/')
        method = event.get('httpMethod', 'GET')
        
        # Handle root path
        if path == '/' and method == 'GET':
            result = index()
            return {
                'statusCode': 200,
                'body': json.dumps(result),
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                }
            }
        elif path == '/health' and method == 'GET':
            result = health()
            return {
                'statusCode': 200,
                'body': json.dumps(result),
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                }
            }
        else:
            return {
                'statusCode': 404,
                'body': json.dumps({'error': f'Route not found: {method} {path}'}),
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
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
                'Access-Control-Allow-Origin': '*'
            }
        }
