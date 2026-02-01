import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { 
  Calendar, 
  TrendingUp, 
  TrendingDown, 
  AlertTriangle,
  Wallet,
  Target
} from 'lucide-react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine
} from 'recharts';
import styles from './Forecast.module.css';

export function Forecast() {
  const [forecastDays, setForecastDays] = useState(30);
  const [currentBalance, setCurrentBalance] = useState(5000);

  const { data: forecastData } = useQuery({
    queryKey: ['forecast', forecastDays, currentBalance],
    queryFn: () => api.getCashFlowForecast(forecastDays, currentBalance),
  });

  const { data: recurringData } = useQuery({
    queryKey: ['recurring'],
    queryFn: () => api.getRecurring(),
  });

  const forecast = forecastData?.data?.forecast || [];
  const summary = forecastData?.data?.summary;
  const recurring = recurringData?.data?.recurring || [];
  const recurringSummary = recurringData?.data?.summary;

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 0,
    }).format(value);
  };

  const chartData = forecast.map(f => ({
    ...f,
    date: new Date(f.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
  }));

  const minBalance = summary?.minimum_balance || 0;
  const balanceChange = (summary?.projected_final_balance || 0) - (summary?.current_balance || 0);

  return (
    <div className={styles.page}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h2 className={styles.title}>Cash Flow Forecast</h2>
          <p className={styles.subtitle}>Predict your future financial position</p>
        </div>
        <div className={styles.headerControls}>
          <div className={styles.controlGroup}>
            <label>Forecast Period</label>
            <select 
              value={forecastDays} 
              onChange={(e) => setForecastDays(Number(e.target.value))}
            >
              <option value={14}>2 Weeks</option>
              <option value={30}>1 Month</option>
              <option value={60}>2 Months</option>
              <option value={90}>3 Months</option>
            </select>
          </div>
          <div className={styles.controlGroup}>
            <label>Current Balance</label>
            <input
              type="number"
              value={currentBalance}
              onChange={(e) => setCurrentBalance(Number(e.target.value))}
              placeholder="Enter balance"
            />
          </div>
        </div>
      </div>

      {/* Summary Cards */}
      <div className={styles.summaryGrid}>
        <div className={styles.summaryCard}>
          <div className={styles.summaryIcon} data-variant="accent">
            <Wallet size={24} />
          </div>
          <div className={styles.summaryContent}>
            <span className={styles.summaryLabel}>Current Balance</span>
            <span className={styles.summaryValue}>{formatCurrency(summary?.current_balance || 0)}</span>
          </div>
        </div>

        <div className={styles.summaryCard}>
          <div className={styles.summaryIcon} data-variant={balanceChange >= 0 ? 'success' : 'danger'}>
            {balanceChange >= 0 ? <TrendingUp size={24} /> : <TrendingDown size={24} />}
          </div>
          <div className={styles.summaryContent}>
            <span className={styles.summaryLabel}>Projected Balance</span>
            <span className={styles.summaryValue}>{formatCurrency(summary?.projected_final_balance || 0)}</span>
            <span className={styles.summaryChange} data-positive={balanceChange >= 0}>
              {balanceChange >= 0 ? '+' : ''}{formatCurrency(balanceChange)}
            </span>
          </div>
        </div>

        <div className={styles.summaryCard}>
          <div className={styles.summaryIcon} data-variant={minBalance < 1000 ? 'danger' : 'warning'}>
            <AlertTriangle size={24} />
          </div>
          <div className={styles.summaryContent}>
            <span className={styles.summaryLabel}>Minimum Balance</span>
            <span className={styles.summaryValue}>{formatCurrency(minBalance)}</span>
            {summary?.low_balance_warning && (
              <span className={styles.warningBadge}>Low Balance Warning</span>
            )}
          </div>
        </div>

        <div className={styles.summaryCard}>
          <div className={styles.summaryIcon} data-variant="info">
            <Target size={24} />
          </div>
          <div className={styles.summaryContent}>
            <span className={styles.summaryLabel}>Net Change</span>
            <span className={styles.summaryValue}>{formatCurrency(summary?.net_change || 0)}</span>
            <span className={styles.summaryMeta}>
              +{formatCurrency(summary?.total_projected_income || 0)} / -{formatCurrency(summary?.total_projected_expense || 0)}
            </span>
          </div>
        </div>
      </div>

      {/* Forecast Chart */}
      <div className={styles.chartCard}>
        <div className={styles.chartHeader}>
          <h3>Balance Projection</h3>
          <span className={styles.chartPeriod}>
            <Calendar size={16} />
            Next {forecastDays} days
          </span>
        </div>
        <div className={styles.chartContainer}>
          <ResponsiveContainer width="100%" height={350}>
            <AreaChart data={chartData} margin={{ top: 20, right: 30, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="balanceGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="var(--color-accent)" stopOpacity={0.2}/>
                  <stop offset="95%" stopColor="var(--color-accent)" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border-subtle)" />
              <XAxis 
                dataKey="date" 
                tick={{ fill: 'var(--color-text-tertiary)', fontSize: 12 }}
                axisLine={{ stroke: 'var(--color-border)' }}
                tickLine={{ stroke: 'var(--color-border)' }}
              />
              <YAxis 
                tick={{ fill: 'var(--color-text-tertiary)', fontSize: 12 }}
                tickFormatter={(value) => `₹${(value / 1000).toFixed(1)}k`}
                axisLine={{ stroke: 'var(--color-border)' }}
                tickLine={{ stroke: 'var(--color-border)' }}
              />
              <Tooltip 
                contentStyle={{
                  background: 'var(--color-surface-1)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 'var(--radius-md)',
                  boxShadow: 'var(--shadow-md)'
                }}
                formatter={(value, name) => {
                  const labels: Record<string, string> = {
                    projected_balance: 'Balance',
                    projected_income: 'Income',
                    projected_expense: 'Expense'
                  };
                  return [formatCurrency(value as number), labels[name as string] || name];
                }}
              />
              <ReferenceLine 
                y={1000} 
                stroke="var(--color-danger)" 
                strokeDasharray="5 5"
                label={{ 
                  value: 'Low Balance Warning', 
                  position: 'right',
                  fill: 'var(--color-danger)',
                  fontSize: 12
                }}
              />
              <Area
                type="monotone"
                dataKey="projected_balance"
                stroke="var(--color-accent)"
                strokeWidth={2}
                fill="url(#balanceGradient)"
                dot={false}
                activeDot={{ r: 6, fill: 'var(--color-accent)' }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recurring Transactions */}
      <div className={styles.recurringSection}>
        <div className={styles.sectionHeader}>
          <h3>Recurring Transactions</h3>
          <span className={styles.recurringSummary}>
            Net Monthly: <strong>{formatCurrency(recurringSummary?.net_recurring || 0)}</strong>
          </span>
        </div>
        
        <div className={styles.recurringGrid}>
          {/* Income */}
          <div className={styles.recurringCard} data-type="income">
            <div className={styles.recurringCardHeader}>
              <TrendingUp size={20} />
              <span>Recurring Income</span>
              <span className={styles.recurringTotal}>{formatCurrency(recurringSummary?.total_recurring_income || 0)}</span>
            </div>
            <div className={styles.recurringList}>
              {recurring.filter(r => r.type === 'income').map((item, index) => (
                <div 
                  key={item.id} 
                  className={styles.recurringItem}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  <div className={styles.recurringItemInfo}>
                    <span className={styles.recurringItemName}>{item.description}</span>
                    <span className={styles.recurringItemFreq}>{item.frequency}</span>
                  </div>
                  <span className={styles.recurringItemAmount} data-type="income">
                    +{formatCurrency(item.amount)}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Expenses */}
          <div className={styles.recurringCard} data-type="expense">
            <div className={styles.recurringCardHeader}>
              <TrendingDown size={20} />
              <span>Recurring Expenses</span>
              <span className={styles.recurringTotal}>{formatCurrency(recurringSummary?.total_recurring_expenses || 0)}</span>
            </div>
            <div className={styles.recurringList}>
              {recurring.filter(r => r.type === 'expense').map((item, index) => (
                <div 
                  key={item.id} 
                  className={styles.recurringItem}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  <div className={styles.recurringItemInfo}>
                    <span className={styles.recurringItemName}>{item.description}</span>
                    <span className={styles.recurringItemFreq}>
                      {item.frequency} · Next: {new Date(item.next_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                    </span>
                  </div>
                  <span className={styles.recurringItemAmount} data-type="expense">
                    -{formatCurrency(item.amount)}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
