"""
MCP Client for Dhandost Financial Assistant
Connects to AgentCore Gateway for financial tools
Supports multi-tenant authentication with user tokens
"""

import os
import logging
from typing import Optional

# Set up logging
logger = logging.getLogger(__name__)

# Import gateway configuration
try:
    from gateway_config import get_gateway_url, get_oauth_config
    GATEWAY_URL = get_gateway_url()
    OAUTH = get_oauth_config()
    logger.info(f"Loaded gateway config: URL={GATEWAY_URL[:50]}...")
except ImportError as e:
    logger.warning(f"Failed to import gateway_config: {e}. Using fallback values.")
    # Fallback configuration
    GATEWAY_URL = os.getenv(
        "AGENTCORE_GATEWAY_MCP_URL",
        "https://dhandost-financial-gateway-b4spevzzvj.gateway.bedrock-agentcore.us-west-2.amazonaws.com/mcp"
    )
    OAUTH = {
        "client_id": os.getenv("AGENTCORE_GATEWAY_CLIENT_ID"),
        "client_secret": os.getenv("AGENTCORE_GATEWAY_CLIENT_SECRET"),
        "token_url": os.getenv("AGENTCORE_GATEWAY_TOKEN_URL", "https://agentcore-30ad8df5.auth.us-west-2.amazoncognito.com/oauth2/token"),
        "scope": os.getenv("AGENTCORE_GATEWAY_SCOPE", "dhandost-financial-gateway/invoke")
    }

if not OAUTH.get("client_id") or not OAUTH.get("client_secret"):
    logger.warning("AGENTCORE_GATEWAY_CLIENT_ID or AGENTCORE_GATEWAY_CLIENT_SECRET not configured. M2M OAuth token fetch will fail until these are set as environment variables.")

# Cache for M2M OAuth token
_cached_token = None
_token_expiry = 0


def get_oauth_token() -> Optional[str]:
    """
    Get M2M OAuth token for AgentCore Gateway authentication.
    Uses client credentials flow.
    """
    global _cached_token, _token_expiry
    
    import time
    import requests
    
    current_time = time.time()
    
    # Return cached token if still valid (with 60s buffer)
    if _cached_token and current_time < _token_expiry - 60:
        logger.debug("Using cached OAuth token")
        return _cached_token
    
    logger.info(f"Fetching new OAuth token from {OAUTH['token_url']}")
    
    try:
        response = requests.post(
            OAUTH["token_url"],
            data={
                "grant_type": "client_credentials",
                "client_id": OAUTH["client_id"],
                "client_secret": OAUTH["client_secret"],
                "scope": OAUTH["scope"]
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=30
        )
        
        logger.info(f"OAuth response status: {response.status_code}")
        
        if response.status_code == 200:
            token_data = response.json()
            _cached_token = token_data.get("access_token")
            expires_in = token_data.get("expires_in", 3600)
            _token_expiry = current_time + expires_in
            logger.info(f"Successfully obtained OAuth token (expires in {expires_in}s)")
            return _cached_token
        else:
            logger.error(f"OAuth token request failed: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.exception(f"Error getting OAuth token: {e}")
        return None


def create_mcp_client_with_token(gateway_url: str, access_token: str):
    """
    Create MCP client with a specific token.
    The token is captured in the closure at creation time.
    """
    from mcp.client.streamable_http import streamablehttp_client
    from strands.tools.mcp.mcp_client import MCPClient
    
    # Capture the token value explicitly
    auth_headers = {"Authorization": f"Bearer {access_token}"}
    logger.info(f"Creating MCP client with auth headers for {gateway_url}")
    
    def client_factory():
        logger.debug(f"MCP client factory called with headers: {list(auth_headers.keys())}")
        return streamablehttp_client(gateway_url, headers=auth_headers)
    
    return MCPClient(client_factory)


def get_streamable_http_mcp_client(user_token: Optional[str] = None):
    """
    Returns an MCP Client compatible with Strands.
    Connects to AgentCore Gateway for financial tools.
    
    Args:
        user_token: User's Cognito ACCESS TOKEN (not ID token).
                   
                   IMPORTANT: The MCP Gateway is configured with 'allowedClients' which
                   validates the 'client_id' claim in the JWT. This claim is ONLY present
                   in Cognito Access Tokens, NOT in ID Tokens.
                   
                   Token Claim Differences:
                   - ID Token: Has 'aud' claim (= app client ID), NO 'client_id' claim
                   - Access Token: Has 'client_id' claim (= app client ID)
                   
                   The Gateway's allowedClients checks for 'client_id', so we must use
                   the Access Token here.
    
    Returns:
        MCPClient configured with authentication
    
    Raises:
        RuntimeError: If no authentication token is provided
    """
    from mcp.client.streamable_http import streamablehttp_client
    from strands.tools.mcp.mcp_client import MCPClient
    
    # Access token is required - Gateway validates 'client_id' claim via allowedClients
    if not user_token:
        logger.error("No access token provided! Gateway requires 'client_id' claim which only exists in access tokens.")
        raise RuntimeError("Access token required for MCP Gateway authentication (ID tokens don't have client_id claim)")
    
    logger.info(f"Using access token for MCP Gateway authentication (token length: {len(user_token)})")
    
    # Log token type detection (for debugging)
    # Access tokens typically have 'client_id' in payload, ID tokens have 'aud'
    try:
        import base64
        import json
        # Decode JWT payload (second part)
        parts = user_token.split('.')
        if len(parts) >= 2:
            # Add padding if needed
            payload_b64 = parts[1] + '=' * (4 - len(parts[1]) % 4)
            payload = json.loads(base64.urlsafe_b64decode(payload_b64))
            has_client_id = 'client_id' in payload
            has_aud = 'aud' in payload
            token_type = 'ACCESS' if has_client_id else ('ID' if has_aud else 'UNKNOWN')
            logger.info(f"Token analysis: type={token_type}, has_client_id={has_client_id}, has_aud={has_aud}")
            if not has_client_id:
                logger.warning("WARNING: Token does not have 'client_id' claim! This may be an ID token instead of Access token.")
    except Exception as e:
        logger.debug(f"Could not decode token for analysis: {e}")
    
    # Create client with access token captured in closure
    return create_mcp_client_with_token(GATEWAY_URL, user_token)


def get_financial_tools_client(
    gateway_url: Optional[str] = None, 
    access_token: Optional[str] = None,
    user_token: Optional[str] = None
):
    """
    Returns an MCP Client specifically for financial tools via AgentCore Gateway.
    
    Args:
        gateway_url: Optional custom gateway URL (uses default if not provided)
        access_token: Optional custom access token (fetches new one if not provided)
        user_token: Optional user token for multi-tenant authentication
    """
    url = gateway_url or GATEWAY_URL
    
    # Priority: user_token > access_token > M2M OAuth
    token = user_token or access_token or get_oauth_token()
    
    if not token:
        raise RuntimeError("No authentication token available")
    
    return create_mcp_client_with_token(url, token)


# For debugging - print configuration on import
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    print(f"Gateway URL: {GATEWAY_URL}")
    print(f"OAuth Token URL: {OAUTH['token_url']}")
    print(f"Client ID: {OAUTH['client_id'][:10]}...")
    
    token = get_oauth_token()
    if token:
        print(f"✓ Successfully obtained OAuth token: {token[:20]}...")
    else:
        print("✗ Failed to obtain OAuth token")
