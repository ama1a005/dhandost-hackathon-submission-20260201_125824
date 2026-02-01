/**
 * DhanDost API Service
 * Handles all communication with the backend
 */

import { fetchAuthSession } from 'aws-amplify/auth';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Get authentication headers from Cognito
async function getAuthHeaders(): Promise<Record<string, string>> {
  try {
    const session = await fetchAuthSession();
    const accessToken = session.tokens?.accessToken?.toString();
    const idToken = session.tokens?.idToken?.toString();
    const userId = session.tokens?.idToken?.payload?.sub as string;

    console.log('🔍 Debug Auth Headers:', {
      hasAccessToken: !!accessToken,
      hasIdToken: !!idToken,
      userId,
      accessTokenLength: accessToken?.length,
      idTokenLength: idToken?.length,
      accessTokenPreview: accessToken?.substring(0, 50) + '...',
      tokenExpiry: session.tokens?.accessToken?.payload?.exp,
      currentTime: Math.floor(Date.now() / 1000),
      tokenUse: session.tokens?.accessToken?.payload?.token_use,
      clientId: session.tokens?.accessToken?.payload?.client_id
    });

    if (idToken) {
      const headers = {
        'Authorization': `Bearer ${idToken}`, // Use ID Token for Cognito User Pool Authorizer
        // X-Access-Token removed to avoid CORS errors (not in allowed headers list)
        'X-User-Id': userId || '', // Allowed in CORS, kept for backend compatibility
      };
      console.log('✅ Sending headers:', Object.keys(headers));
      return headers;
    }
  } catch (error) {
    console.warn('❌ Auth error:', error);
  }
  console.warn('⚠️ No access token, using anonymous headers');
  return {};
}

export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  pagination?: {
    total: number;
    limit: number;
    offset: number;
    has_more: boolean;
  };
}

export interface Transaction {
  transaction_id: string;
  user_id: string;
  amount: number;
  description: string;
  merchant: string;
  transaction_type: 'income' | 'expense';
  category: string;
  date: string;
  location?: string;
  tags?: string[];
  notes?: string;
  created_at: string;
}

export interface Budget {
  budget_id: string;
  user_id: string;
  category: string;
  amount: number;
  spent: number;
  period: 'weekly' | 'monthly' | 'yearly';
  is_active: boolean;
}

export interface BudgetTracking {
  budget_id: string;
  category: string;
  budget: number;
  spent: number;
  remaining: number;
  percentage: number;
  status: 'on_track' | 'moderate' | 'warning' | 'exceeded';
  period: string;
}

export interface Insight {
  id: string;
  type: 'warning' | 'alert' | 'positive' | 'info';
  category: string;
  title: string;
  message: string;
  priority: 'high' | 'medium' | 'low';
  action?: string;
}

export interface CashFlowForecast {
  date: string;
  day: number;
  projected_income: number;
  projected_expense: number;
  net_change: number;
  projected_balance: number;
}

export interface Split {
  split_id: string;
  description: string;
  total_amount: number;
  paid_by: string;
  participants: string[];
  shares: Record<string, number>;
  status: 'pending' | 'settled';
  created_at: string;
  settled_at?: string;
}

export interface RecurringTransaction {
  id: string;
  description: string;
  amount: number;
  frequency: string;
  category: string;
  next_date: string;
  type: 'income' | 'expense';
}

class ApiService {
  private baseUrl: string;

  constructor() {
    this.baseUrl = API_BASE_URL;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    const url = `${this.baseUrl}${endpoint}`;

    // Get authentication headers for multi-tenant data isolation
    const authHeaders = await getAuthHeaders();

    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...authHeaders,
      ...options.headers,
    };

    try {
      const response = await fetch(url, {
        ...options,
        headers,
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => 'Unknown error');
        console.error(`API Error ${response.status}:`, errorText);
        throw new Error(`API Error: ${response.status} - ${errorText}`);
      }

      return await response.json();
    } catch (error) {
      console.error('API Request failed:', error);
      // DISABLED: Mock data fallback - show real errors instead
      // return this.getMockData(endpoint, options.method || 'GET') as ApiResponse<T>;

      // Return empty data instead of mock data
      return {
        success: false,
        data: [] as unknown as T,
        message: error instanceof Error ? error.message : 'API request failed'
      };
    }
  }

  // Transactions
  async getTransactions(params?: {
    start_date?: string;
    end_date?: string;
    category?: string;
    type?: string;
    limit?: number;
    offset?: number;
  }): Promise<ApiResponse<Transaction[]>> {
    const queryParams = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined) queryParams.append(key, String(value));
      });
    }
    const query = queryParams.toString();
    return this.request<Transaction[]>(`/transactions${query ? `?${query}` : ''}`);
  }

  async createTransaction(transaction: Partial<Transaction>): Promise<ApiResponse<Transaction>> {
    return this.request<Transaction>('/transactions', {
      method: 'POST',
      body: JSON.stringify(transaction),
    });
  }

  async updateTransaction(id: string, transaction: Partial<Transaction>): Promise<ApiResponse<Transaction>> {
    return this.request<Transaction>(`/transactions/${id}`, {
      method: 'PUT',
      body: JSON.stringify(transaction),
    });
  }

  async deleteTransaction(id: string): Promise<ApiResponse<void>> {
    return this.request<void>(`/transactions/${id}`, {
      method: 'DELETE',
    });
  }

  async getTransactionSummary(params?: {
    start_date?: string;
    end_date?: string;
  }): Promise<ApiResponse<{
    total_income: number;
    total_expenses: number;
    net_savings: number;
    savings_rate: number;
    expense_to_income_ratio: number;
    transaction_count: number;
  }>> {
    const queryParams = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined) queryParams.append(key, String(value));
      });
    }
    const query = queryParams.toString();
    return this.request(`/transactions/summary${query ? `?${query}` : ''}`);
  }

  async getTransactionAggregates(groupBy: 'category' | 'type' | 'month' | 'week'): Promise<ApiResponse<{
    group: string;
    total: number;
    count: number;
    average: number;
  }[]>> {
    return this.request(`/transactions/aggregate?group_by=${groupBy}`);
  }

  // Categories
  async getCategories(): Promise<ApiResponse<{
    categories: string[];
    category_keywords: Record<string, string[]>;
  }>> {
    return this.request('/categories');
  }

  async classifyTransaction(description: string, merchant?: string): Promise<ApiResponse<{
    category: string;
    confidence: number;
    suggestions: { category: string; score: number }[];
  }>> {
    return this.request('/categories/classify', {
      method: 'POST',
      body: JSON.stringify({ description, merchant }),
    });
  }

  // Budgets
  async getBudgets(): Promise<ApiResponse<Budget[]>> {
    return this.request<Budget[]>('/budgets');
  }

  async createBudget(budget: Partial<Budget>): Promise<ApiResponse<Budget>> {
    return this.request<Budget>('/budgets', {
      method: 'POST',
      body: JSON.stringify(budget),
    });
  }

  async updateBudget(id: string, budget: Partial<Budget>): Promise<ApiResponse<Budget>> {
    return this.request<Budget>(`/budgets/${id}`, {
      method: 'PUT',
      body: JSON.stringify(budget),
    });
  }

  async deleteBudget(id: string): Promise<ApiResponse<void>> {
    return this.request<void>(`/budgets/${id}`, {
      method: 'DELETE',
    });
  }

  async getBudgetTracking(): Promise<ApiResponse<{
    tracking: BudgetTracking[];
    summary: {
      total_budget: number;
      total_spent: number;
      total_remaining: number;
      overall_percentage: number;
    };
  }>> {
    return this.request('/budgets/tracking');
  }

  async adaptBudgets(oldIncome: number, newIncome: number): Promise<ApiResponse<{
    income_change: {
      old_income: number;
      new_income: number;
      change_percentage: number;
    };
    adapted_budgets: {
      category: string;
      old_budget: number;
      new_budget: number;
      change: number;
    }[];
    recommendation: string;
  }>> {
    return this.request('/budgets/adapt', {
      method: 'POST',
      body: JSON.stringify({ old_income: oldIncome, new_income: newIncome }),
    });
  }

  // Forecasting
  async getCashFlowForecast(days: number = 30, currentBalance: number = 5000): Promise<ApiResponse<{
    forecast: CashFlowForecast[];
    summary: {
      current_balance: number;
      projected_final_balance: number;
      total_projected_income: number;
      total_projected_expense: number;
      net_change: number;
      minimum_balance: number;
      low_balance_warning: boolean;
    };
  }>> {
    return this.request(`/forecast/cashflow?days=${days}&current_balance=${currentBalance}`);
  }

  async checkLiquidity(
    currentBalance: number,
    emergencyFundTarget: number = 3000,
    upcomingExpenses: number = 2000
  ): Promise<ApiResponse<{
    current_balance: number;
    upcoming_expenses: number;
    available_liquidity: number;
    emergency_fund_target: number;
    emergency_fund_coverage: number;
    status: string;
    message: string;
  }>> {
    return this.request(
      `/forecast/liquidity?current_balance=${currentBalance}&emergency_fund_target=${emergencyFundTarget}&upcoming_expenses=${upcomingExpenses}`
    );
  }

  // Insights
  async getInsights(): Promise<ApiResponse<{
    insights: Insight[];
    health_score: number;
    summary: {
      total_income: number;
      total_expenses: number;
      net_savings: number;
      savings_rate: number;
      budgets_exceeded: number;
      total_budgets: number;
    };
  }>> {
    return this.request('/insights');
  }

  async getIncomeExpenseVisualization(months: number = 6): Promise<ApiResponse<{
    monthly_data: {
      month: string;
      month_key: string;
      income: number;
      expenses: number;
      savings: number;
      savings_rate: number;
    }[];
    totals: {
      total_income: number;
      total_expenses: number;
      total_savings: number;
      average_monthly_income: number;
      average_monthly_expenses: number;
      average_monthly_savings: number;
    };
  }>> {
    return this.request(`/analysis/income-expense?months=${months}`);
  }

  // Analysis
  async analyzeImpact(
    amount: number,
    transactionType: 'income' | 'expense',
    category: string,
    currentBalance: number
  ): Promise<ApiResponse<{
    transaction: { amount: number; type: string; category: string };
    balance_impact: {
      before: number;
      after: number;
      change: number;
      change_percentage: number;
    };
    budget_impact?: {
      category: string;
      budget_limit: number;
      current_spent: number;
      after_spent: number;
      current_percentage: number;
      after_percentage: number;
      will_exceed: boolean;
    };
    warnings: { type: string; severity: string; message: string }[];
    recommendation: string;
  }>> {
    return this.request('/analysis/impact', {
      method: 'POST',
      body: JSON.stringify({
        amount,
        transaction_type: transactionType,
        category,
        current_balance: currentBalance,
      }),
    });
  }

  async detectAnomalies(): Promise<ApiResponse<{
    anomalies: {
      transaction_id: string;
      amount: number;
      description: string;
      merchant: string;
      date: string;
      flags: string[];
      risk_score: number;
    }[];
    count: number;
    statistics: {
      mean: number;
      std: number;
      min: number;
      max: number;
      count: number;
    };
  }>> {
    return this.request('/analysis/anomalies');
  }

  // Split Payments
  async getSplits(): Promise<ApiResponse<Split[]>> {
    return this.request<Split[]>('/splits');
  }

  async createSplit(split: {
    total_amount: number;
    description: string;
    participants: string[];
    paid_by?: string;
    split_type?: 'equal' | 'percentage' | 'exact';
  }): Promise<ApiResponse<Split>> {
    return this.request<Split>('/splits', {
      method: 'POST',
      body: JSON.stringify(split),
    });
  }

  async settleSplit(splitId: string, amount?: number): Promise<ApiResponse<{
    settlement_id: string;
    split_id: string;
    settled_by: string;
    amount: number;
    settled_at: string;
  }>> {
    return this.request(`/splits/${splitId}/settle`, {
      method: 'POST',
      body: JSON.stringify({ amount }),
    });
  }

  async getSplitBalances(): Promise<ApiResponse<{
    owed_to_me: { from: string; amount: number; description: string }[];
    i_owe: { to: string; amount: number; description: string }[];
    summary: {
      total_owed_to_me: number;
      total_i_owe: number;
      net_position: number;
    };
  }>> {
    return this.request('/splits/balances');
  }

  // Recurring Transactions
  async getRecurring(): Promise<ApiResponse<{
    recurring: RecurringTransaction[];
    summary: {
      total_recurring_expenses: number;
      total_recurring_income: number;
      net_recurring: number;
    };
  }>> {
    return this.request('/recurring');
  }

  async createRecurring(recurring: Partial<RecurringTransaction>): Promise<ApiResponse<RecurringTransaction>> {
    return this.request<RecurringTransaction>('/recurring', {
      method: 'POST',
      body: JSON.stringify(recurring),
    });
  }

  // User Profile
  async getUserProfile(): Promise<ApiResponse<any>> {
    return this.request('/users/profile');
  }

  async updateUserProfile(profile: any): Promise<ApiResponse<any>> {
    return this.request('/users/profile', {
      method: 'PUT',
      body: JSON.stringify(profile),
    });
  }

  // Bank Statements
  async uploadBankStatement(data: {
    file_content: string;
    file_type: string;
    bank_name?: string;
  }): Promise<ApiResponse<{
    transactions_found: number;
    transactions_saved: number;
    summary: any;
    sample_transactions: Transaction[];
  }>> {
    return this.request('/statements/upload', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // Fi Money Integration
  async getFiMoneyStatus(userId: string): Promise<ApiResponse<{
    authenticated: boolean;
    expiresAt?: number;
  }>> {
    return this.request(`/fi-money-status?user_id=${userId}`);
  }

  async confirmFiMoneyAuth(userId: string, sessionId: string, loginUrl: string): Promise<ApiResponse<{
    success: boolean;
    expiresAt: number;
  }>> {
    return this.request('/fi-money-confirm', {
      method: 'POST',
      body: JSON.stringify({
        user_id: userId,
        session_id: sessionId,
        login_url: loginUrl
      }),
    });
  }

  // Mock data for development
  // @ts-expect-error - Mock data helper kept for reference
  private getMockData(endpoint: string, method: string): ApiResponse<unknown> {
    // Transaction Summary
    if (endpoint.includes('/transactions/summary')) {
      return {
        success: true,
        data: {
          total_income: 9500,
          total_expenses: 6800,
          net_savings: 2700,
          savings_rate: 28.42,
          expense_to_income_ratio: 71.58,
          transaction_count: 47
        }
      };
    }

    // Transaction Aggregates
    if (endpoint.includes('/transactions/aggregate')) {
      return {
        success: true,
        data: [
          { group: 'housing', total: 1800, count: 2, average: 900 },
          { group: 'groceries', total: 650, count: 12, average: 54.17 },
          { group: 'dining', total: 480, count: 15, average: 32 },
          { group: 'transportation', total: 320, count: 8, average: 40 },
          { group: 'entertainment', total: 180, count: 6, average: 30 },
          { group: 'utilities', total: 285, count: 4, average: 71.25 },
          { group: 'shopping', total: 520, count: 7, average: 74.29 },
          { group: 'healthcare', total: 150, count: 2, average: 75 }
        ]
      };
    }

    // Transactions List
    if (endpoint.includes('/transactions') && method === 'GET') {
      const transactions = this.generateMockTransactions();
      return {
        success: true,
        data: transactions,
        pagination: { total: transactions.length, limit: 50, offset: 0, has_more: false }
      };
    }

    // Categories
    if (endpoint.includes('/categories') && !endpoint.includes('classify')) {
      return {
        success: true,
        data: {
          categories: ['groceries', 'dining', 'transportation', 'utilities', 'entertainment', 'shopping', 'healthcare', 'education', 'housing', 'income', 'transfer', 'subscriptions', 'investments', 'personal_care', 'other'],
          category_keywords: {}
        }
      };
    }

    // Budget Tracking
    if (endpoint.includes('/budgets/tracking')) {
      return {
        success: true,
        data: {
          tracking: [
            { budget_id: '1', category: 'groceries', budget: 600, spent: 520, remaining: 80, percentage: 86.67, status: 'warning', period: 'monthly' },
            { budget_id: '2', category: 'dining', budget: 300, spent: 180, remaining: 120, percentage: 60, status: 'moderate', period: 'monthly' },
            { budget_id: '3', category: 'entertainment', budget: 200, spent: 75, remaining: 125, percentage: 37.5, status: 'on_track', period: 'monthly' },
            { budget_id: '4', category: 'transportation', budget: 400, spent: 320, remaining: 80, percentage: 80, status: 'warning', period: 'monthly' },
            { budget_id: '5', category: 'shopping', budget: 350, spent: 420, remaining: -70, percentage: 120, status: 'exceeded', period: 'monthly' },
            { budget_id: '6', category: 'utilities', budget: 300, spent: 285, remaining: 15, percentage: 95, status: 'warning', period: 'monthly' },
          ],
          summary: {
            total_budget: 2150,
            total_spent: 1800,
            total_remaining: 350,
            overall_percentage: 83.72
          }
        }
      };
    }

    // Budgets List
    if (endpoint.includes('/budgets')) {
      return {
        success: true,
        data: [
          { budget_id: '1', category: 'groceries', amount: 600, spent: 520, period: 'monthly', is_active: true },
          { budget_id: '2', category: 'dining', amount: 300, spent: 180, period: 'monthly', is_active: true },
          { budget_id: '3', category: 'entertainment', amount: 200, spent: 75, period: 'monthly', is_active: true },
          { budget_id: '4', category: 'transportation', amount: 400, spent: 320, period: 'monthly', is_active: true },
          { budget_id: '5', category: 'shopping', amount: 350, spent: 420, period: 'monthly', is_active: true },
        ]
      };
    }

    // Cash Flow Forecast
    if (endpoint.includes('/forecast/cashflow')) {
      const forecast = this.generateMockForecast();
      return {
        success: true,
        data: {
          forecast,
          summary: {
            current_balance: 5000,
            projected_final_balance: forecast[forecast.length - 1].projected_balance,
            total_projected_income: 4500,
            total_projected_expense: 3200,
            net_change: 1300,
            minimum_balance: Math.min(...forecast.map(f => f.projected_balance)),
            low_balance_warning: false
          }
        }
      };
    }

    // Insights
    if (endpoint.includes('/insights')) {
      return {
        success: true,
        data: {
          insights: [
            { id: '1', type: 'warning', category: 'budget', title: 'Shopping Budget Exceeded', message: 'You\'ve spent ₹4,200 of your ₹3,500 budget (120%)', priority: 'high', action: 'Reduce shopping spending' },
            { id: '2', type: 'warning', category: 'budget', title: 'Groceries Budget Warning', message: '86.67% of budget used with 8 days remaining', priority: 'medium', action: 'Monitor grocery spending' },
            { id: '3', type: 'positive', category: 'savings', title: 'Good Savings Rate', message: 'Your savings rate of 28.42% is above average!', priority: 'low', action: 'Consider investing the surplus' },
            { id: '4', type: 'info', category: 'spending', title: 'Dining Spending Stable', message: 'Your dining expenses are 12% lower than last month', priority: 'low' }
          ],
          health_score: 72,
          summary: {
            total_income: 9500,
            total_expenses: 6800,
            net_savings: 2700,
            savings_rate: 28.42,
            budgets_exceeded: 1,
            total_budgets: 6
          }
        }
      };
    }

    // Income vs Expense Visualization
    if (endpoint.includes('/analysis/income-expense')) {
      return {
        success: true,
        data: {
          monthly_data: [
            { month: 'August 2025', month_key: '2025-08', income: 4200, expenses: 3100, savings: 1100, savings_rate: 26.19 },
            { month: 'September 2025', month_key: '2025-09', income: 4350, expenses: 3400, savings: 950, savings_rate: 21.84 },
            { month: 'October 2025', month_key: '2025-10', income: 4500, expenses: 3200, savings: 1300, savings_rate: 28.89 },
            { month: 'November 2025', month_key: '2025-11', income: 4500, expenses: 3600, savings: 900, savings_rate: 20 },
            { month: 'December 2025', month_key: '2025-12', income: 5200, expenses: 4100, savings: 1100, savings_rate: 21.15 },
            { month: 'January 2026', month_key: '2026-01', income: 4500, expenses: 3250, savings: 1250, savings_rate: 27.78 }
          ],
          totals: {
            total_income: 27250,
            total_expenses: 20650,
            total_savings: 6600,
            average_monthly_income: 4541.67,
            average_monthly_expenses: 3441.67,
            average_monthly_savings: 1100
          }
        }
      };
    }

    // Anomalies
    if (endpoint.includes('/analysis/anomalies')) {
      return {
        success: true,
        data: {
          anomalies: [
            { transaction_id: 'a1', amount: 850, description: 'Large electronics purchase', merchant: 'Best Buy', date: '2026-01-15', flags: ['unusual_amount'], risk_score: 45 },
            { transaction_id: 'a2', amount: 500, description: 'Wire transfer', merchant: 'Bank Transfer', date: '2026-01-10', flags: ['round_amount'], risk_score: 25 }
          ],
          count: 2,
          statistics: { mean: 85.5, std: 120.3, min: 8.5, max: 850, count: 47 }
        }
      };
    }

    // Splits
    if (endpoint.includes('/splits/balances')) {
      return {
        success: true,
        data: {
          owed_to_me: [
            { from: 'Alex', amount: 45, description: 'Dinner split' },
            { from: 'Jordan', amount: 30, description: 'Movie tickets' }
          ],
          i_owe: [
            { to: 'Sam', amount: 22.5, description: 'Uber ride' }
          ],
          summary: { total_owed_to_me: 75, total_i_owe: 22.5, net_position: 52.5 }
        }
      };
    }

    if (endpoint.includes('/splits')) {
      return {
        success: true,
        data: [
          { split_id: '1', description: 'Dinner at Olive Garden', total_amount: 135, paid_by: 'default_user', participants: ['default_user', 'Alex', 'Jordan'], shares: { default_user: 45, Alex: 45, Jordan: 45 }, status: 'pending', created_at: '2026-01-20T19:30:00' },
          { split_id: '2', description: 'Movie tickets', total_amount: 60, paid_by: 'default_user', participants: ['default_user', 'Jordan'], shares: { default_user: 30, Jordan: 30 }, status: 'pending', created_at: '2026-01-18T15:00:00' }
        ]
      };
    }

    // Recurring
    if (endpoint.includes('/recurring')) {
      return {
        success: true,
        data: {
          recurring: [
            { id: '1', description: 'Netflix', amount: 15.99, frequency: 'monthly', category: 'entertainment', next_date: '2026-02-01', type: 'expense' },
            { id: '2', description: 'Spotify', amount: 9.99, frequency: 'monthly', category: 'entertainment', next_date: '2026-02-05', type: 'expense' },
            { id: '3', description: 'Gym Membership', amount: 50, frequency: 'monthly', category: 'personal_care', next_date: '2026-02-01', type: 'expense' },
            { id: '4', description: 'Rent', amount: 1500, frequency: 'monthly', category: 'housing', next_date: '2026-02-01', type: 'expense' },
            { id: '5', description: 'Salary', amount: 4500, frequency: 'monthly', category: 'income', next_date: '2026-02-15', type: 'income' }
          ],
          summary: {
            total_recurring_expenses: 1575.98,
            total_recurring_income: 4500,
            net_recurring: 2924.02
          }
        }
      };
    }

    // Default
    return { success: true, data: {} };
  }

  private generateMockTransactions(): Transaction[] {
    const categories = ['groceries', 'dining', 'transportation', 'utilities', 'entertainment', 'shopping', 'healthcare', 'income'];
    const merchants: Record<string, string[]> = {
      groceries: ['Whole Foods', 'Trader Joe\'s', 'Costco', 'Safeway'],
      dining: ['Starbucks', 'Chipotle', 'Olive Garden', 'Local Cafe'],
      transportation: ['Uber', 'Shell', 'Chevron', 'Metro'],
      utilities: ['Electric Co', 'Water Utility', 'Internet Provider'],
      entertainment: ['Netflix', 'Spotify', 'AMC Theaters', 'Steam'],
      shopping: ['Amazon', 'Target', 'Best Buy', 'Nordstrom'],
      healthcare: ['CVS Pharmacy', 'Kaiser', 'Walgreens'],
      income: ['Employer Inc', 'Freelance Client', 'Dividend Payment']
    };

    const transactions: Transaction[] = [];
    const now = new Date();

    for (let i = 0; i < 30; i++) {
      const category = categories[Math.floor(Math.random() * categories.length)];
      const isIncome = category === 'income';
      const merchantList = merchants[category] || ['General Store'];
      const merchant = merchantList[Math.floor(Math.random() * merchantList.length)];

      const date = new Date(now);
      date.setDate(date.getDate() - i);

      transactions.push({
        transaction_id: `txn_${i}`,
        user_id: 'default_user',
        amount: isIncome ? 1500 + Math.random() * 3000 : 10 + Math.random() * 150,
        description: `${isIncome ? 'Payment from' : 'Purchase at'} ${merchant}`,
        merchant,
        transaction_type: isIncome ? 'income' : 'expense',
        category,
        date: date.toISOString(),
        location: 'San Francisco, CA',
        created_at: date.toISOString()
      });
    }

    return transactions.sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime());
  }

  private generateMockForecast(): CashFlowForecast[] {
    const forecast: CashFlowForecast[] = [];
    let balance = 5000;
    const now = new Date();

    for (let i = 1; i <= 30; i++) {
      const date = new Date(now);
      date.setDate(date.getDate() + i);
      const dayOfMonth = date.getDate();

      // Income on 15th
      const income = dayOfMonth === 15 ? 4500 : 0;
      // Rent on 1st
      const expense = dayOfMonth === 1 ? 1500 : 80 + Math.random() * 40;

      balance += income - expense;

      forecast.push({
        date: date.toISOString().split('T')[0],
        day: i,
        projected_income: Math.round(income * 100) / 100,
        projected_expense: Math.round(expense * 100) / 100,
        net_change: Math.round((income - expense) * 100) / 100,
        projected_balance: Math.round(balance * 100) / 100
      });
    }

    return forecast;
  }
}

export const api = new ApiService();
// Types are exported inline above

export default new ApiService();
