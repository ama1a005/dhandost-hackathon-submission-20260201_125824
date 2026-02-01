# 💰 DhanDost - Your AI-Powered Financial Friend

<div align="center">

**"Making Financial Wisdom Accessible to Everyone"**

[🎥 Watch Demo](#-demo) • [🚀 Quick Start](#-quick-start) • [📖 Documentation](#-documentation) • [🏆 Features](#-key-features)

</div>

---

## 🎯 Problem Statement

### The Financial Literacy Crisis

**68% of people** don't understand their own finances. Managing money across multiple bank accounts, investments, loans, and budgets is overwhelming:

❌ **Scattered Financial Data**
- Bank accounts spread across 5+ platforms
- No unified view of net worth
- Manual tracking of expenses is tedious

❌ **Lack of Personalized Guidance**
- Generic financial advice doesn't fit individual situations
- Expensive financial advisors ($150-300/hour)
- Complex financial jargon alienates users

❌ **Poor Financial Decision Making**
- "Can I afford this purchase?" - No easy answer
- Missing budget tracking leading to overspending
- No forecasting of future cash flow

❌ **Time-Consuming Money Management**
- Hours spent categorizing transactions
- Manual budget updates
- Delayed insights into spending patterns

---

## 💡 Our Solution: DhanDost

**DhanDost** is an **AI-powered financial assistant** that consolidates your entire financial life into one intelligent platform, providing personalized guidance through natural conversation.

### 🌟 The Magic

```
You: "Can I buy a car worth $30,000?"

DhanDost: 
🔍 Analyzing your complete financial picture...
✓ Current balance: $45,000 across 3 accounts
✓ Monthly income: $8,000
✓ Monthly expenses: $4,200
✓ Emergency fund: $12,000 (3 months covered)
✓ 6-month forecast after purchase: Healthy

✅ Yes, you can afford it! Here's why:
• You'll have $15,000 left as emergency fund
• Monthly loan payment (~$500) fits your budget
• Your savings rate will drop from 47% to 40%
• Recommend: Put down $10,000 to reduce loan cost

💡 Pro tip: Wait 2 months to save an extra $5,000 
   for down payment. This saves $2,400 in interest!
```

---

## 🏗️ Architecture

### High-Level System Design

```mermaid
graph TB
    subgraph "Frontend Layer"
        A[React TypeScript SPA]
        A1[Dashboard]
        A2[Chat Interface]
        A3[Budget Tracker]
        A4[Insights]
    end
    
    subgraph "Authentication"
        B[AWS Cognito]
        B1[User Pool]
        B2[JWT Tokens]
    end
    
    subgraph "API Layer"
        C[API Gateway]
        C1[REST API]
        C2[WebSocket API]
    end
    
    subgraph "Backend Services"
        D[Lambda Functions]
        D1[Transaction Service]
        D2[Budget Service]
        D3[Insights Service]
        D4[Split Payment Service]
    end
    
    subgraph "AI Agent Core"
        E[AWS Bedrock AgentCore]
        E1[Claude 3.5 Sonnet]
        E2[Tool Orchestration]
        E3[Memory Management]
    end
    
    subgraph "AI Tools & MCP"
        F[MCP Gateway]
        F1[Fi Money Integration]
        F2[Chart Generation]
        F3[Market Research]
        F4[Transaction Analysis]
    end
    
    subgraph "Data Layer"
        G[DynamoDB]
        G1[Transactions Table]
        G2[Budgets Table]
        G3[Chat Sessions]
        G4[User Profiles]
    end
    
    subgraph "External APIs"
        H[Fi Money API]
        I[Perplexity AI]
        J[Finnhub API]
    end
    
    A --> B
    B --> C
    C --> D
    C --> E
    D --> G
    E --> E1
    E --> E2
    E --> E3
    E2 --> F
    F --> F1
    F --> F2
    F --> F3
    F --> F4
    F1 --> H
    F3 --> I
    F3 --> J
    
    style A fill:#61dafb,stroke:#333,stroke-width:2px,color:#000
    style E fill:#FF9900,stroke:#333,stroke-width:3px,color:#fff
    style F fill:#00C853,stroke:#333,stroke-width:2px,color:#fff
    style G fill:#4051B5,stroke:#333,stroke-width:2px,color:#fff
```

### Detailed AI Agent Architecture

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API Gateway
    participant Bedrock Agent
    participant MCP Gateway
    participant Fi Money
    participant DynamoDB
    
    User->>Frontend: "What's my net worth?"
    Frontend->>API Gateway: POST /invocations
    API Gateway->>Bedrock Agent: Stream conversation
    
    Bedrock Agent->>Bedrock Agent: Analyze query
    Note over Bedrock Agent: Determines need for<br/>financial data
    
    Bedrock Agent->>MCP Gateway: call_tool(fetch_fi_money_data)
    MCP Gateway->>Fi Money: GET /net_worth
    Fi Money-->>MCP Gateway: {accounts, investments, loans}
    MCP Gateway-->>Bedrock Agent: Consolidated data
    
    Bedrock Agent->>Bedrock Agent: Generate insights
    Bedrock Agent->>DynamoDB: Store conversation
    Bedrock Agent-->>Frontend: Stream response with charts
    Frontend-->>User: Display net worth + visualization
```

### Data Flow Architecture

```mermaid
flowchart LR
    subgraph "User Financial Data Sources"
        A1[Bank Accounts]
        A2[Investments]
        A3[Credit Cards]
        A4[Loans]
        A5[EPF/PF]
    end
    
    subgraph "Fi Money Aggregation"
        B[Fi Money API]
    end
    
    subgraph "DhanDost Platform"
        C[MCP Integration Layer]
        D[AI Agent Processing]
        E[Data Storage]
        F[Analytics Engine]
    end
    
    subgraph "User Experience"
        G[Conversational AI]
        H[Visual Dashboards]
        I[Smart Insights]
        J[Automated Budgets]
    end
    
    A1 --> B
    A2 --> B
    A3 --> B
    A4 --> B
    A5 --> B
    
    B --> C
    C --> D
    D --> E
    D --> F
    
    D --> G
    D --> H
    F --> I
    F --> J
    
    style B fill:#00C853,stroke:#333,stroke-width:2px
    style D fill:#FF9900,stroke:#333,stroke-width:3px,color:#fff
    style G fill:#61dafb,stroke:#333,stroke-width:2px,color:#000
```

---

## 🏆 Key Features

### 🤖 AI-Powered Conversational Finance

- **Natural Language Understanding**: Ask questions like you're talking to a financial advisor
- **Context-Aware Responses**: AI remembers your financial situation across conversations
- **Multi-Turn Conversations**: Have back-and-forth discussions to refine advice
- **Intelligent Tool Orchestration**: Automatically fetches data from multiple sources

**Example Queries:**
- "Can I afford a vacation next month?"
- "Show me where I'm overspending"
- "What's my investment portfolio performance?"
- "Help me create a budget for eating out"

### 💰 Complete Financial Visibility

- **Unified Net Worth View**: See all accounts, investments, loans in one place
- **Real-Time Synchronization**: Data updates automatically via Fi Money integration
- **Multi-Account Support**: Aggregate 10+ bank accounts
- **Investment Tracking**: Mutual funds, stocks, EPF, NPS

### 📊 Smart Insights & Analytics

- **Spending Pattern Analysis**: AI identifies spending trends
- **Budget Recommendations**: Personalized budget suggestions
- **Cash Flow Forecasting**: Predict future financial health
- **Anomaly Detection**: Get alerts for unusual transactions

### 📈 Interactive Visualizations

- **Dynamic Charts**: Spending trends, income vs expenses, net worth growth
- **Mermaid Diagrams**: Visual representation of financial flows
- **Category Breakdowns**: Pie charts for expense distribution
- **Time-Series Analysis**: Track changes over months/years

### 🎯 Goal-Based Planning

- **Budget Creation**: Set budgets by category with AI assistance
- **Goal Tracking**: Save for house, car, vacation, emergency fund
- **Progress Monitoring**: Visual indicators of goal completion
- **Smart Alerts**: Notifications when approaching budget limits

### 👥 Split Payment Management

- **Group Expense Tracking**: Split bills with friends/roommates
- **Automatic Calculations**: Fair split based on participation
- **Settlement Tracking**: Who owes whom how much
- **Payment History**: Complete audit trail

### 🔒 Bank-Level Security

- **AWS Cognito Authentication**: Industry-standard user management
- **Multi-Tenant Architecture**: Complete data isolation between users
- **Encrypted Storage**: All data encrypted at rest and in transit
- **JWT Authorization**: Secure API access

---

## 🛠️ Tech Stack

### Frontend
- **React 18** with TypeScript - Modern UI framework
- **Vite** - Lightning-fast build tool
- **React Query** - Efficient data fetching & caching
- **Lucide Icons** - Beautiful icon library
- **CSS Modules** - Scoped styling
- **Chart.js** - Interactive data visualizations

### Backend - AI Agent
- **AWS Bedrock AgentCore** - Serverless AI agent runtime
- **Claude 3.5 Sonnet** - State-of-the-art LLM
- **Strands Agents** - Agent framework for tool orchestration
- **MCP (Model Context Protocol)** - Standardized tool integration
- **Python 3.13** - Agent implementation language

### Backend - REST API
- **AWS Lambda** - Serverless compute
- **API Gateway** - API management & routing
- **Python Chalice** - Serverless framework for Python
- **DynamoDB** - NoSQL database for scalability

### External Integrations
- **Fi Money API** - Financial data aggregation (Bank accounts, investments, loans)
- **Perplexity AI** - Market research & stock analysis
- **Finnhub API** - Real-time stock market data

### Infrastructure
- **AWS CloudFormation** - Infrastructure as Code
- **AWS CloudWatch** - Logging & monitoring
- **AWS S3** - Static file storage
- **Vercel** - Frontend deployment & CDN

---

## 🎥 Demo

### Live Demo
🔗 **[Try DhanDost Live](https://dhandost-theta.vercel.app)**
---

## 🚀 Quick Start

### Prerequisites

```bash
# Required
- Node.js 18+ 
- Python 3.9+
- AWS Account (Free tier works!)
- AWS CLI configured

# Optional (for full features)
- Fi Money API access
- Perplexity API key
- Finnhub API key
```

### Installation (5 Minutes)

```bash
# 1. Clone the repository
git clone https://github.com/your-org/dhandost.git
cd dhandost

# 2. Install frontend dependencies
cd frontend
npm install

# 3. Install backend dependencies
cd ../dhandost
pip install -r requirements.txt

cd ../FinancialAssistantBackend
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env
# Edit .env with your AWS credentials and API keys

# 5. Run locally
cd ../frontend
npm run dev
# Visit http://localhost:5173
```

### Deploy to Production (15 Minutes)

```bash
# 1. Deploy Backend API
cd FinancialAssistantBackend
./deploy-backend.sh

# 2. Deploy AI Agent
cd ../dhandost
./deploy-agent.sh

# 3. Deploy Frontend
cd ../frontend
npm run build
vercel --prod
```

**📖 See [COMPLETE_DEPLOYMENT_STEPS.md](./COMPLETE_DEPLOYMENT_STEPS.md) for detailed instructions**

---

## 💡 Innovation Highlights

### 🎯 What Makes DhanDost Unique?

1. **Transparent AI Operations**
   - Users see what tools the AI is using in real-time
   - Complete visibility into data sources
   - Builds trust through transparency

2. **MCP-Based Tool Architecture**
   - Standardized tool integration
   - Easy to extend with new data sources
   - Clean separation of concerns

3. **Real-Time Streaming Responses**
   - No waiting for complete responses
   - See AI thinking process
   - Tool execution shown live

4. **Holistic Financial View**
   - Aggregates ALL financial accounts
   - Not just banking - investments, loans, EPF, everything
   - Powered by Fi Money's comprehensive integration

5. **Conversational Interface**
   - No forms to fill
   - No complex menus
   - Just ask questions naturally

---

## 🎯 Use Cases

### Personal Finance Management
- Track daily expenses across all accounts
- Get spending insights and recommendations
- Set and monitor budgets

### Investment Planning
- Analyze portfolio performance
- Get stock market insights
- Understand mutual fund allocations

### Debt Management
- Track all loans and credit cards
- Plan debt payoff strategies
- Optimize interest payments

### Group Expense Management
- Split bills with roommates
- Track shared expenses for trips
- Settle group payments fairly

### Financial Goal Setting
- Save for house down payment
- Plan for emergency fund
- Budget for vacation

---

## 📊 Impact & Metrics

### Target Audience
- **Primary**: Young professionals (25-40 years) managing multiple accounts
- **Secondary**: Families tracking household expenses
- **Tertiary**: Freelancers with variable income

### Expected Impact
- ⏰ **Save 5+ hours/month** on manual financial tracking
- 💰 **Save 15-20%** on unnecessary spending through insights
- 📈 **Increase savings rate** by average of 25%
- 🎯 **Achieve financial goals** 40% faster

### Scalability
- **Serverless architecture** → Scales to millions of users
- **Pay-per-use pricing** → Cost-efficient from day 1
- **Multi-region deployment** → Global availability

---

## 🏅 Hackathon Category Fit

### Best Use of AWS Services
- ✅ AWS Bedrock AgentCore - Core AI functionality
- ✅ AWS Lambda - Serverless compute
- ✅ AWS DynamoDB - Scalable database
- ✅ AWS Cognito - User authentication
- ✅ AWS API Gateway - API management
- ✅ AWS CloudWatch - Monitoring

### Most Innovative Use of AI
- ✅ Intelligent tool orchestration
- ✅ Context-aware conversations
- ✅ Real-time streaming responses
- ✅ Transparent AI operations
- ✅ Multi-turn conversation memory

### Best FinTech Solution
- ✅ Comprehensive financial aggregation
- ✅ Personalized insights
- ✅ Budget automation
- ✅ Investment tracking
- ✅ Split payment management

---

## 🗂️ Project Structure

```
dhandost/
├── frontend/                      # React TypeScript Frontend
│   ├── src/
│   │   ├── components/           # Reusable UI components
│   │   │   ├── Tool.tsx          # Tool execution visualizer
│   │   │   ├── Source.tsx        # Source citation component
│   │   │   ├── Loader.tsx        # Loading indicators
│   │   │   └── MessageRenderer.tsx # Chat message renderer
│   │   ├── pages/                # Application pages
│   │   │   ├── Chat.tsx          # AI chat interface
│   │   │   ├── Dashboard.tsx     # Financial overview
│   │   │   ├── Budgets.tsx       # Budget management
│   │   │   ├── Insights.tsx      # AI-powered insights
│   │   │   └── Settings.tsx      # User settings
│   │   ├── services/             # API clients
│   │   │   ├── api.ts            # REST API client
│   │   │   └── chat.ts           # AI chat service
│   │   └── types/                # TypeScript definitions
│   └── package.json
│
├── dhandost/                      # AI Agent Backend
│   ├── src/
│   │   ├── main.py               # Agent entry point
│   │   ├── chart_tools.py        # Visualization tools
│   │   ├── fi_mcp/               # Fi Money integration
│   │   │   ├── server.py         # MCP server
│   │   │   └── tool_schemas.py   # Tool definitions
│   │   └── market_research/      # Market analysis tools
│   └── .bedrock_agentcore.yaml   # Agent configuration
│
├── FinancialAssistantBackend/     # REST API Backend
│   ├── standalone_lambda.py      # Lambda handler
│   ├── smart_insights.py         # Insights engine
│   └── bank_statement_processor.py # Statement parser
│
└── Documentation/                 # Comprehensive docs
    ├── ARCHITECTURE.md           # System architecture
    ├── API.md                    # API documentation
    ├── DEPLOYMENT_GUIDE.md       # Deployment steps
    └── CHAT_UI_GUIDE.md          # UI implementation guide
```

---

## 👥 Team

### 🏗️ Architecture & Development
- **Lead Developer**: Full-stack implementation
- **AI Specialist**: Bedrock AgentCore integration
- **UI/UX Designer**: Interface design & user flow

### 🎯 Project Links
- **GitHub**: [github.com/your-org/dhandost](https://github.com/your-org/dhandost)
- **Live Demo**: [dhandost-theta.vercel.app](https://dhandost-theta.vercel.app)
- **Presentation**: [View Slides](#)
- **Demo Video**: [Watch on YouTube](#)

---

## 📖 Documentation

Comprehensive documentation available:

- 📘 **[ARCHITECTURE.md](./ARCHITECTURE.md)** - System design & technical decisions
- 📗 **[API.md](./API.md)** - Complete API reference
- 📙 **[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)** - Production deployment
- 📕 **[CHAT_UI_GUIDE.md](./CHAT_UI_GUIDE.md)** - Chat interface implementation
- 📔 **[CHAT_UI_ENHANCEMENT_SUMMARY.md](./CHAT_UI_ENHANCEMENT_SUMMARY.md)** - Recent enhancements
- 📓 **[FINAL_SUMMARY.md](./FINAL_SUMMARY.md)** - Complete feature summary

---

## 🚧 Roadmap

### Phase 1: MVP ✅ (Current)
- [x] AI-powered chat interface
- [x] Fi Money integration
- [x] Budget tracking
- [x] Transaction management
- [x] Real-time tool visualization

### Phase 2: Enhanced Intelligence (Next 2 Months)
- [ ] Predictive cash flow modeling
- [ ] Automated bill payment reminders
- [ ] Tax optimization suggestions
- [ ] Credit score integration
- [ ] Investment recommendations

### Phase 3: Social Features (Next 4 Months)
- [ ] Family account sharing
- [ ] Group budgets
- [ ] Social spending comparisons
- [ ] Shared financial goals
- [ ] Referral rewards

### Phase 4: Advanced Analytics (Next 6 Months)
- [ ] Machine learning spending predictions
- [ ] Personalized saving strategies
- [ ] Retirement planning calculator
- [ ] Real estate affordability analysis
- [ ] Business expense tracking

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Commit your changes**: `git commit -m 'Add amazing feature'`
4. **Push to the branch**: `git push origin feature/amazing-feature`
5. **Open a Pull Request**

See [CONTRIBUTING.md](./CONTRIBUTING.md) for detailed guidelines.

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](./LICENSE) file for details.

---

## 🙏 Acknowledgments

- **AWS Bedrock Team** - For the powerful AgentCore platform
- **Fi Money** - For comprehensive financial data aggregation
- **Anthropic** - For Claude 3.5 Sonnet
- **React Team** - For the amazing frontend framework
- **Open Source Community** - For the countless libraries that made this possible

---

## 📞 Contact & Support

- **Email**: support@dhandost.com
- **GitHub Issues**: [Report a bug](https://github.com/your-org/dhandost/issues)
- **Twitter**: [@DhanDostApp](https://twitter.com/DhanDostApp)
- **Discord**: [Join our community](https://discord.gg/dhandost)

---

<div align="center">

### 🌟 Star this repo if you find it useful!

**Made with ❤️ using AWS Bedrock, React, and Python**

[⬆ Back to Top](#-dhandost---your-ai-powered-financial-friend)

</div>
