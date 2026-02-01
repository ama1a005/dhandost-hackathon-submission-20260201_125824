# Fi Money MCP Server Integration

This module integrates Fi Money's consolidated financial data with the DhanDost Financial Assistant via MCP (Model Context Protocol).

## Overview

Fi Money provides access to:
- Bank accounts (savings, salary, current)
- Mutual funds & investment apps
- Stocks & direct equity
- EPF & retirement accounts
- Gold (digital and physical)
- Fixed deposits
- Insurance policies
- Credit cards & loans

## 🔐 Passcode Authentication Flow

All Fi Money tools require a **passcode** for secure access:

### How It Works

1. **User asks a question** that requires Fi Money data (net worth, portfolio, etc.)
2. **Agent detects** the need for Fi Money tools
3. **Agent asks user** for their Fi MCP passcode (if not already provided)
4. **User provides passcode** from Fi Money app
5. **Agent calls Fi Money tools** with the passcode
6. **If passcode expires** (30 min), agent asks for a new one

### Getting a Passcode

Users obtain a passcode from the Fi Money app:
1. Open Fi Money app
2. Go to Net Worth Dashboard
3. Tap "Talk to AI" → "Get Passcode"
4. Share the 6-digit passcode

**Note:** Passcodes expire after 30 minutes for security.

### Error Handling

| Error | Meaning | Action |
|-------|---------|--------|
| `PASSCODE_REQUIRED` | No passcode provided | Ask user for passcode |
| `PASSCODE_INVALID` | Passcode format wrong | Ask user to regenerate |
| `PASSCODE_EXPIRED` | Passcode > 30 min old | Ask user for new passcode |

## Available Tools

| Tool | Description |
|------|-------------|
| `fi_get_net_worth` | Get total net worth with asset/liability breakdown |
| `fi_analyze_portfolio` | AI-powered portfolio analysis with insights |
| `fi_project_financial_goal` | Project feasibility of financial goals |
| `fi_get_transaction_history` | Transactions across all linked accounts |
| `fi_identify_portfolio_mistakes` | Detect common portfolio mistakes |
| `fi_get_asset_allocation` | Detailed asset allocation breakdown |

**All tools require `user_id` and `fi_passcode` parameters.**

## Deployment

### Prerequisites

1. AWS CLI configured with credentials
2. Existing AgentCore Gateway (`dhandost-financial-gateway`)
3. IAM role with Lambda and Bedrock permissions

### Deploy to Gateway

```bash
# From project root
python scripts/deploy_fi_money_mcp.py
```

This will:
1. Create/update Lambda function `dhandost-fi-money-tools`
2. Add Lambda invoke permission for the gateway
3. Create gateway target `fi-money-tools`

### Verify Deployment

```bash
# List gateway targets
aws bedrock-agentcore-control list-gateway-targets \
  --gateway-identifier dhandost-financial-gateway-b4spevzzvj \
  --region us-west-2
```

## Local Testing

```bash
cd dhandost/src
python -m fi_mcp.server
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FI_API_ENDPOINT` | Fi Money API endpoint | `https://api.fi.money/mcp` |
| `FI_MCP_PASSCODE` | Fi Money MCP passcode (from Fi app) | - |
| `FI_MONEY_ENABLED` | Enable/disable Fi Money integration | `true` |

### Fi Money Setup

1. Download Fi Money app
2. Go to Net Worth Dashboard → Talk to AI → Get Passcode
3. Set the passcode as `FI_MCP_PASSCODE` environment variable
4. Passcode expires in 30 minutes (security feature)

## Architecture

```
┌─────────────────┐     ┌─────────────────────────────────────┐
│   DhanDost      │     │     AgentCore Gateway               │
│   Agent         │────▶│  dhandost-financial-gateway         │
│   (main.py)     │     │                                     │
└─────────────────┘     │  ┌─────────────────────────────┐   │
                        │  │ Target: financial-tools      │   │
                        │  │ (Transaction, Budget, etc.)  │   │
                        │  └─────────────────────────────┘   │
                        │                                     │
                        │  ┌─────────────────────────────┐   │
                        │  │ Target: fi-money-tools       │   │
                        │  │ (Net Worth, Portfolio, etc.) │   │
                        │  └─────────────────────────────┘   │
                        └─────────────────────────────────────┘
                                         │
                           ┌─────────────┴─────────────┐
                           ▼                           ▼
                  ┌─────────────────┐        ┌─────────────────┐
                  │ dhandost-       │        │ dhandost-fi-    │
                  │ financial-tools │        │ money-tools     │
                  │ (Lambda)        │        │ (Lambda)        │
                  └─────────────────┘        └─────────────────┘
```

## Usage in Agent

The Fi Money tools are automatically available through the MCP gateway. The agent's system prompt includes guidance on when to use Fi Money tools vs DhanDost tools:

- **DhanDost Tools**: Active transaction management, budgeting, day-to-day tracking
- **Fi Money Tools**: Complete financial picture, investment analysis, goal planning

## Security Notes

- Fi Money passcode expires in 30 minutes (regenerate from app)
- All data access is read-only
- PII (PAN, Voter ID, etc.) is sanitized before responses
- Multi-tenant isolation via user_id in all tool calls
