"""
Cognito Trigger Lambda Functions for DhanDost
Handles user lifecycle events in Cognito and syncs with DynamoDB
"""

import json
import boto3
import os
from datetime import datetime
from decimal import Decimal

# DynamoDB setup
dynamodb = boto3.resource('dynamodb', region_name=os.environ.get('AWS_REGION', 'us-west-2'))
USERS_TABLE = os.environ.get('USERS_TABLE', 'dhandost_users')


def post_confirmation_handler(event, context):
    """
    Cognito Post Confirmation Trigger
    Called after a user confirms their email/phone
    Creates a new user record in DynamoDB
    """
    print(f"Post Confirmation Event: {json.dumps(event)}")
    
    try:
        # Extract user attributes
        user_attributes = event.get('request', {}).get('userAttributes', {})
        cognito_username = event.get('userName', '')
        trigger_source = event.get('triggerSource', '')
        
        # Get user details
        user_id = user_attributes.get('sub', cognito_username)
        email = user_attributes.get('email', '')
        name = user_attributes.get('name', '')
        email_verified = user_attributes.get('email_verified', 'false') == 'true'
        
        # Create user record in DynamoDB
        user_item = {
            'user_id': user_id,
            'email': email,
            'name': name,
            'email_verified': email_verified,
            'cognito_username': cognito_username,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'status': 'active',
            'onboarding_completed': False,
            'settings': {
                'currency': 'INR',
                'notification_preferences': {
                    'email': True,
                    'push': True,
                    'budget_alerts': True,
                    'weekly_summary': True
                },
                'default_categories': []
            },
            'profile': {
                'monthly_income': Decimal('0'),
                'savings_goal_percentage': Decimal('20'),
                'emergency_fund_target': Decimal('0')
            }
        }
        
        # Save to DynamoDB
        table = dynamodb.Table(USERS_TABLE)
        table.put_item(Item=user_item)
        
        print(f"✓ User {user_id} created successfully in DynamoDB")
        
    except Exception as e:
        print(f"✗ Error creating user in DynamoDB: {e}")
        # Don't raise exception - allow signup to complete
        # The user can still use the app, we'll create the record later
    
    # Return the event to continue the Cognito flow
    return event


def pre_token_generation_handler(event, context):
    """
    Cognito Pre Token Generation Trigger
    Called before tokens are generated
    Can add custom claims to the tokens
    """
    print(f"Pre Token Generation Event: {json.dumps(event)}")
    
    try:
        # Extract user attributes
        user_attributes = event.get('request', {}).get('userAttributes', {})
        user_id = user_attributes.get('sub', '')
        
        # Optionally, look up additional user info from DynamoDB
        table = dynamodb.Table(USERS_TABLE)
        response = table.get_item(Key={'user_id': user_id})
        user_data = response.get('Item', {})
        
        # Add custom claims to the ID token
        claims_to_override = {
            'onboarding_completed': str(user_data.get('onboarding_completed', False)).lower(),
            'user_status': user_data.get('status', 'active')
        }
        
        # Set claims override for group updates
        event['response']['claimsOverrideDetails'] = {
            'claimsToAddOrOverride': claims_to_override
        }
        
        print(f"✓ Added custom claims for user {user_id}")
        
    except Exception as e:
        print(f"✗ Error in pre-token generation: {e}")
        # Don't fail token generation
    
    return event


def user_migration_handler(event, context):
    """
    Cognito User Migration Trigger
    Called when a user doesn't exist in User Pool but tries to sign in
    Can migrate users from legacy systems
    """
    print(f"User Migration Event: {json.dumps(event)}")
    
    # For now, just reject the migration
    # This would be used if migrating from another auth system
    
    return event


def custom_message_handler(event, context):
    """
    Cognito Custom Message Trigger
    Called before verification/confirmation messages are sent
    Allows customization of email/SMS messages
    """
    print(f"Custom Message Event: {json.dumps(event)}")
    
    trigger_source = event.get('triggerSource', '')
    
    if trigger_source == 'CustomMessage_SignUp':
        # Customize signup verification email
        event['response']['emailSubject'] = 'Welcome to DhanDost - Verify Your Email'
        event['response']['emailMessage'] = f"""
        Welcome to DhanDost! 🎉
        
        Your verification code is: {event['request']['codeParameter']}
        
        Enter this code in the app to verify your email and start managing your finances smarter.
        
        Happy saving!
        The DhanDost Team
        """
    
    elif trigger_source == 'CustomMessage_ForgotPassword':
        # Customize password reset email
        event['response']['emailSubject'] = 'DhanDost - Reset Your Password'
        event['response']['emailMessage'] = f"""
        Hi there,
        
        You requested to reset your DhanDost password.
        
        Your reset code is: {event['request']['codeParameter']}
        
        If you didn't request this, please ignore this email.
        
        The DhanDost Team
        """
    
    return event


def lambda_handler(event, context):
    """
    Main Lambda handler that routes to specific trigger handlers
    """
    trigger_source = event.get('triggerSource', '')
    
    print(f"Trigger Source: {trigger_source}")
    
    if trigger_source in ['PostConfirmation_ConfirmSignUp', 'PostConfirmation_ConfirmForgotPassword']:
        return post_confirmation_handler(event, context)
    elif trigger_source == 'TokenGeneration_HostedAuth' or trigger_source.startswith('TokenGeneration_'):
        return pre_token_generation_handler(event, context)
    elif trigger_source == 'UserMigration_Authentication':
        return user_migration_handler(event, context)
    elif trigger_source.startswith('CustomMessage_'):
        return custom_message_handler(event, context)
    else:
        print(f"Unknown trigger source: {trigger_source}")
        return event
