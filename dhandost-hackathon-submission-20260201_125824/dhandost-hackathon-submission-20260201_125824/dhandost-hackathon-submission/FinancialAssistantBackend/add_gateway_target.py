#!/usr/bin/env python3
"""
Script to add financial tools Lambda as a target to AgentCore Gateway
"""

import boto3
import json
import time

# Configuration
REGION = "us-west-2"
GATEWAY_ID = "dhandost-financial-gateway-b4spevzzvj"
LAMBDA_ARN = "arn:aws:lambda:us-west-2:508591324954:function:dhandost-financial-tools"
GATEWAY_ROLE_ARN = "arn:aws:iam::508591324954:role/AgentCoreGatewayExecutionRole"
TARGET_NAME = "financial-tools"

# Tool schemas for the financial tools
TOOL_SCHEMAS = [
    {
        "name": "transaction_manager",
        "description": "Manage financial transactions - add, get, list, and aggregate transactions. Supports actions: add_transaction, get_transaction, list_transactions, aggregate_transactions, get_income_summary",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform: add_transaction, get_transaction, list_transactions, aggregate_transactions, get_income_summary"},
                "user_id": {"type": "string", "description": "User identifier"},
                "transaction_id": {"type": "string", "description": "Transaction ID"},
                "amount": {"type": "number", "description": "Transaction amount"},
                "description": {"type": "string", "description": "Transaction description"},
                "merchant": {"type": "string", "description": "Merchant name"},
                "transaction_type": {"type": "string", "description": "Type: income or expense"},
                "category": {"type": "string", "description": "Transaction category"},
                "group_by": {"type": "string", "description": "Aggregation grouping"},
                "limit": {"type": "integer", "description": "Maximum number of results"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "category_classifier",
        "description": "Classify transactions into meaningful categories. Supports actions: classify, classify_batch, get_categories, suggest_category",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform"},
                "description": {"type": "string", "description": "Transaction description to classify"},
                "merchant": {"type": "string", "description": "Merchant name"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "budget_manager",
        "description": "Manage budgets - create, update, track spending, and adapt budgets based on income changes. Supports actions: create_budget, update_budget, get_budgets, track_spending, adapt_budget, get_budget_recommendations",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform"},
                "user_id": {"type": "string", "description": "User identifier"},
                "budget_id": {"type": "string", "description": "Budget ID"},
                "category": {"type": "string", "description": "Budget category"},
                "amount": {"type": "number", "description": "Budget amount"},
                "period": {"type": "string", "description": "Budget period"},
                "new_income": {"type": "number", "description": "New income for adaptation"},
                "old_income": {"type": "number", "description": "Old income for adaptation"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "cash_flow_forecaster",
        "description": "Forecast short-term cash flow and liquidity. Supports actions: forecast, liquidity_check, predict_balance, recurring_analysis",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform"},
                "user_id": {"type": "string", "description": "User identifier"},
                "days_ahead": {"type": "integer", "description": "Number of days to forecast"},
                "current_balance": {"type": "number", "description": "Current account balance"},
                "emergency_fund_target": {"type": "number", "description": "Emergency fund target"},
                "upcoming_expenses": {"type": "number", "description": "Known upcoming expenses"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "anomaly_detector",
        "description": "Detect suspicious or fraudulent activity. Supports actions: detect, analyze_transaction, get_risk_score, get_alerts",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform"},
                "user_id": {"type": "string", "description": "User identifier"},
                "amount": {"type": "number", "description": "Transaction amount"},
                "description": {"type": "string", "description": "Transaction description"},
                "merchant": {"type": "string", "description": "Merchant name"},
                "location": {"type": "string", "description": "Transaction location"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "impact_analyzer",
        "description": "Show financial impact of transactions (before vs after). Supports actions: analyze_impact, simulate_purchase, what_if_analysis",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform"},
                "user_id": {"type": "string", "description": "User identifier"},
                "amount": {"type": "number", "description": "Transaction amount"},
                "transaction_type": {"type": "string", "description": "Type: income or expense"},
                "current_balance": {"type": "number", "description": "Current balance"},
                "monthly_income": {"type": "number", "description": "Monthly income"},
                "current_income": {"type": "number", "description": "Current income"},
                "current_expenses": {"type": "number", "description": "Current expenses"},
                "scenario": {"type": "string", "description": "What-if scenario type"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "split_pay_manager",
        "description": "Manage split-pay or group-based transactions. Supports actions: create_split, get_splits, settle_split, calculate_balances, get_owed",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform"},
                "user_id": {"type": "string", "description": "User identifier"},
                "split_id": {"type": "string", "description": "Split ID"},
                "total_amount": {"type": "number", "description": "Total amount to split"},
                "description": {"type": "string", "description": "Split description"},
                "paid_by": {"type": "string", "description": "User who paid"},
                "split_type": {"type": "string", "description": "Split type: equal, percentage, exact"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "insights_generator",
        "description": "Generate financial insights and signals. Supports actions: generate_insights, overspending_check, behavior_analysis, get_recommendations, income_vs_expense",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform"},
                "user_id": {"type": "string", "description": "User identifier"},
                "months": {"type": "integer", "description": "Number of months for analysis"}
            },
            "required": ["action"]
        }
    }
]


def add_lambda_permission():
    """Add permission for gateway to invoke Lambda"""
    lambda_client = boto3.client('lambda', region_name=REGION)
    
    try:
        lambda_client.add_permission(
            FunctionName=LAMBDA_ARN,
            StatementId='AgentCoreGatewayInvoke',
            Action='lambda:InvokeFunction',
            Principal='bedrock-agentcore.amazonaws.com',
            SourceArn=f"arn:aws:bedrock-agentcore:{REGION}:508591324954:gateway/{GATEWAY_ID}"
        )
        print(f"✓ Added Lambda invoke permission for gateway")
    except lambda_client.exceptions.ResourceConflictException:
        print(f"✓ Lambda permission already exists")
    except Exception as e:
        print(f"⚠ Error adding Lambda permission: {e}")


def create_gateway_target():
    """Create the gateway target with financial tools"""
    client = boto3.client('bedrock-agentcore-control', region_name=REGION)
    
    target_config = {
        'mcp': {
            'lambda': {
                'lambdaArn': LAMBDA_ARN,
                'toolSchema': {
                    'inlinePayload': TOOL_SCHEMAS
                }
            }
        }
    }
    
    print(f"Creating gateway target with {len(TOOL_SCHEMAS)} tools...")
    
    try:
        response = client.create_gateway_target(
            gatewayIdentifier=GATEWAY_ID,
            name=TARGET_NAME,
            targetConfiguration=target_config,
            credentialProviderConfigurations=[
                {'credentialProviderType': 'GATEWAY_IAM_ROLE'}
            ]
        )
        
        target_id = response.get('targetId')
        print(f"✓ Created target: {target_id}")
        
        # Wait for target to be ready
        print("Waiting for target to be ready...")
        for i in range(10):
            time.sleep(3)
            status_response = client.get_gateway_target(
                gatewayIdentifier=GATEWAY_ID,
                targetId=target_id
            )
            status = status_response.get('status')
            print(f"  Status: {status}")
            if status == 'READY':
                print("✓ Target is ready!")
                break
            elif status == 'FAILED':
                print(f"✗ Target creation failed: {status_response.get('statusReasons')}")
                break
        
        return response
        
    except Exception as e:
        print(f"✗ Error creating target: {e}")
        raise


if __name__ == "__main__":
    print("=" * 60)
    print("Adding Financial Tools to AgentCore Gateway")
    print("=" * 60)
    print(f"Gateway ID: {GATEWAY_ID}")
    print(f"Lambda ARN: {LAMBDA_ARN}")
    print(f"Tools: {len(TOOL_SCHEMAS)}")
    print("=" * 60)
    
    # Add Lambda permission
    add_lambda_permission()
    
    # Create gateway target
    result = create_gateway_target()
    
    print("\n" + "=" * 60)
    print("Gateway Target Created Successfully!")
    print("=" * 60)
    print(f"Target ID: {result.get('targetId')}")
    print(f"Gateway URL: https://{GATEWAY_ID}.gateway.bedrock-agentcore.{REGION}.amazonaws.com/mcp")
