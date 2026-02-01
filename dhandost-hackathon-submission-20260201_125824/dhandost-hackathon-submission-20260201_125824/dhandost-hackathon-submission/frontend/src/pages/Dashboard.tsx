import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { 
  TrendingUp, 
  TrendingDown, 
  Wallet, 
  PiggyBank,
  ArrowUpRight,
  ArrowDownRight,
  ArrowRight,
  AlertTriangle,
  CheckCircle2,
  Lightbulb
} from 'lucide-react';
import { 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell
} from 'recharts';
import styles from './Dashboard.module.css';

const CATEGORY_COLORS: Record<string, string> = {
  housing: '#2d6a7a',
  groceries: '#4a9463',
  dining: '#d4a574',
  transportation: '#7a8b99',
  entertainment: '#9c7ab8',
  utilities: '#5a7a9c',
  shopping: '#c47a7a',
  healthcare: '#6a9a8a',
  other: '#8a8a8a'
};

export function Dashboard() {
  const { data: summaryData } = useQuery({
    queryKey: ['transactionSummary'],
    queryFn: () => api.getTransactionSummary(),
  });

  const { data: budgetData } = useQuery({
    queryKey: ['budgetTracking'],
    queryFn: () => api.getBudgetTracking(),
  });

  const { data: insightsData } = useQuery({
    queryKey: ['insights'],
    queryFn: () => api.getInsights(),
  });

  const { data: incomeExpenseData } = useQuery({
    queryKey: ['incomeExpense'],
    queryFn: () => api.getIncomeExpenseVisualization(6),
  });

  const { data: aggregateData } = useQuery({
    queryKey: ['aggregates'],
    queryFn: () => api.getTransactionAggregates('category'),
  });

  const summary = summaryData?.data;
  const budgets = budgetData?.data;
  const insights = insightsData?.data;
  const chartData = incomeExpenseData?.data?.monthly_data || [];
  const categoryData = aggregateData?.data || [];

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(value);
  };

  const pieData = categoryData.slice(0, 6).map(item => ({
    name: item.group.charAt(0).toUpperCase() + item.group.slice(1),
    value: item.total,
    color: CATEGORY_COLORS[item.group] || CATEGORY_COLORS.other
  }));

  return (
    <div className={styles.dashboard}>
      {/* Key Metrics */}
      <section className={styles.metricsSection}>
        <div className={styles.metricCard}>
          <div className={styles.metricIcon} data-variant="income">
            <Wallet size={24} />
          </div>
          <div className={styles.metricContent}>
            <span className={styles.metricLabel}>Total Income</span>
            <span className={styles.metricValue}>{formatCurrency(summary?.total_income || 0)}</span>
            <span className={styles.metricChange} data-positive>
              <ArrowUpRight size={14} />
              This month
            </span>
          </div>
        </div>

        <div className={styles.metricCard}>
          <div className={styles.metricIcon} data-variant="expense">
            <TrendingDown size={24} />
          </div>
          <div className={styles.metricContent}>
            <span className={styles.metricLabel}>Total Expenses</span>
            <span className={styles.metricValue}>{formatCurrency(summary?.total_expenses || 0)}</span>
            <span className={styles.metricChange} data-negative>
              <ArrowDownRight size={14} />
              This month
            </span>
          </div>
        </div>

        <div className={styles.metricCard}>
          <div className={styles.metricIcon} data-variant="savings">
            <PiggyBank size={24} />
          </div>
          <div className={styles.metricContent}>
            <span className={styles.metricLabel}>Net Savings</span>
            <span className={styles.metricValue}>{formatCurrency(summary?.net_savings || 0)}</span>
            <span className={styles.metricChange} data-positive>
              <TrendingUp size={14} />
              {summary?.savings_rate?.toFixed(1)}% savings rate
            </span>
          </div>
        </div>

        <div className={styles.metricCard}>
          <div className={styles.metricIcon} data-variant="health">
            <TrendingUp size={24} />
          </div>
          <div className={styles.metricContent}>
            <span className={styles.metricLabel}>Financial Health</span>
            <span className={styles.metricValue}>{insights?.health_score || 0}/100</span>
            <div className={styles.healthBar}>
              <div 
                className={styles.healthBarFill} 
                style={{ 
                  width: `${insights?.health_score || 0}%`,
                  backgroundColor: 
                    (insights?.health_score || 0) >= 80 ? '#4a9463' :
                    (insights?.health_score || 0) >= 60 ? '#d4a574' :
                    (insights?.health_score || 0) >= 40 ? '#c47a7a' : '#c44a4a'
                }}
              />
            </div>
            <span className={styles.metricChange} data-positive={(insights?.health_score || 0) >= 70}>
              {(insights?.health_score || 0) >= 80 ? '✓ Excellent' :
               (insights?.health_score || 0) >= 60 ? '○ Good' :
               (insights?.health_score || 0) >= 40 ? '△ Fair' : '⚠ Needs Attention'}
            </span>
          </div>
        </div>
      </section>

      {/* Charts Row */}
      <section className={styles.chartsRow}>
        {/* Income vs Expenses Chart */}
        <div className={styles.chartCard}>
          <div className={styles.chartHeader}>
            <h3>Income vs Expenses</h3>
            <span className={styles.chartPeriod}>Last 6 months</span>
          </div>
          <div className={styles.chartContainer}>
            <ResponsiveContainer width="100%" height={280}>
              <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="incomeGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#2d6a7a" stopOpacity={0.2}/>
                    <stop offset="95%" stopColor="#2d6a7a" stopOpacity={0}/>
                  </linearGradient>
                  <linearGradient id="expenseGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#c47a7a" stopOpacity={0.2}/>
                    <stop offset="95%" stopColor="#c47a7a" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-subtle)" />
                <XAxis 
                  dataKey="month" 
                  tick={{ fill: 'var(--color-text-tertiary)', fontSize: 12 }}
                  tickFormatter={(value) => value.split(' ')[0].slice(0, 3)}
                  axisLine={{ stroke: 'var(--color-border)' }}
                />
                <YAxis 
                  tick={{ fill: 'var(--color-text-tertiary)', fontSize: 12 }}
                  tickFormatter={(value) => `₹${value / 1000}k`}
                  axisLine={{ stroke: 'var(--color-border)' }}
                />
                <Tooltip 
                  contentStyle={{
                    background: 'var(--color-surface-1)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 'var(--radius-md)',
                    boxShadow: 'var(--shadow-md)'
                  }}
                  formatter={(value) => [formatCurrency(value as number), '']}
                />
                <Area 
                  type="monotone" 
                  dataKey="income" 
                  stroke="#2d6a7a" 
                  strokeWidth={2}
                  fill="url(#incomeGradient)" 
                  name="Income"
                />
                <Area 
                  type="monotone" 
                  dataKey="expenses" 
                  stroke="#c47a7a" 
                  strokeWidth={2}
                  fill="url(#expenseGradient)" 
                  name="Expenses"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className={styles.chartLegend}>
            <div className={styles.legendItem}>
              <span className={styles.legendDot} style={{ background: '#2d6a7a' }} />
              Income
            </div>
            <div className={styles.legendItem}>
              <span className={styles.legendDot} style={{ background: '#c47a7a' }} />
              Expenses
            </div>
          </div>
        </div>

        {/* Spending by Category */}
        <div className={styles.chartCard}>
          <div className={styles.chartHeader}>
            <h3>Spending by Category</h3>
            <span className={styles.chartPeriod}>This month</span>
          </div>
          <div className={styles.pieChartContainer}>
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={2}
                  dataKey="value"
                >
                  {pieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  formatter={(value) => [formatCurrency(value as number), '']}
                  contentStyle={{
                    background: 'var(--color-surface-1)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 'var(--radius-md)',
                    boxShadow: 'var(--shadow-md)'
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className={styles.categoryList}>
              {pieData.map((item) => (
                <div key={item.name} className={styles.categoryItem}>
                  <span 
                    className={styles.categoryDot} 
                    style={{ background: item.color }} 
                  />
                  <span className={styles.categoryName}>{item.name}</span>
                  <span className={styles.categoryValue}>{formatCurrency(item.value)}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Bottom Row */}
      <section className={styles.bottomRow}>
        {/* Budget Progress */}
        <div className={styles.budgetCard}>
          <div className={styles.cardHeader}>
            <h3>Budget Progress</h3>
            <a href="/budgets" className={styles.cardLink}>View all</a>
          </div>
          <div className={styles.budgetList}>
            {budgets?.tracking?.slice(0, 5).map((budget) => (
              <div key={budget.budget_id} className={styles.budgetItem}>
                <div className={styles.budgetInfo}>
                  <span className={styles.budgetCategory}>
                    {budget.category.charAt(0).toUpperCase() + budget.category.slice(1)}
                  </span>
                  <span className={styles.budgetAmount}>
                    {formatCurrency(budget.spent)} / {formatCurrency(budget.budget)}
                  </span>
                </div>
                <div className={styles.budgetProgress}>
                  <div 
                    className={styles.budgetProgressBar}
                    data-status={budget.status}
                    style={{ width: `${Math.min(budget.percentage, 100)}%` }}
                  />
                </div>
                <span 
                  className={styles.budgetStatus}
                  data-status={budget.status}
                >
                  {budget.percentage.toFixed(0)}%
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Insights */}
        <div className={styles.insightsCard}>
          <div className={styles.cardHeader}>
            <h3>Insights & Alerts</h3>
            <a href="/insights" className={styles.cardLink}>View all</a>
          </div>
          <div className={styles.insightsList}>
            {insights?.insights?.slice(0, 4).map((insight) => (
              <div key={insight.id} className={styles.insightItem} data-type={insight.type}>
                <div className={styles.insightIcon}>
                  {insight.type === 'warning' && <AlertTriangle size={18} />}
                  {insight.type === 'alert' && <AlertTriangle size={18} />}
                  {insight.type === 'positive' && <CheckCircle2 size={18} />}
                  {insight.type === 'info' && <Lightbulb size={18} />}
                </div>
                <div className={styles.insightContent}>
                  <span className={styles.insightTitle}>{insight.title}</span>
                  <span className={styles.insightMessage}>{insight.message}</span>
                  {insight.action && (
                    <span className={styles.insightAction}>
                      <ArrowRight size={14} />
                      {insight.action}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
