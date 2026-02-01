import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { 
  AlertTriangle, 
  CheckCircle, 
  Info, 
  TrendingUp,
  TrendingDown,
  Shield,
  Target,
  Zap
} from 'lucide-react';
import styles from './Insights.module.css';

export function Insights() {
  const { data: insightsData } = useQuery({
    queryKey: ['insights'],
    queryFn: () => api.getInsights(),
  });

  const { data: anomaliesData } = useQuery({
    queryKey: ['anomalies'],
    queryFn: () => api.detectAnomalies(),
  });

  const insights = insightsData?.data?.insights || [];
  const healthScore = insightsData?.data?.health_score || 0;
  const summary = insightsData?.data?.summary;
  const anomalies = anomaliesData?.data?.anomalies || [];

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 0,
    }).format(value);
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'success';
    if (score >= 60) return 'accent';
    if (score >= 40) return 'warning';
    return 'danger';
  };

  const getScoreLabel = (score: number) => {
    if (score >= 80) return 'Excellent';
    if (score >= 60) return 'Good';
    if (score >= 40) return 'Fair';
    return 'Needs Attention';
  };

  const warningInsights = insights.filter(i => i.type === 'warning' || i.type === 'alert');
  const positiveInsights = insights.filter(i => i.type === 'positive');
  const infoInsights = insights.filter(i => i.type === 'info');

  return (
    <div className={styles.page}>
      {/* Health Score Section */}
      <section className={styles.healthSection}>
        <div className={styles.healthCard}>
          <div className={styles.healthScore}>
            <svg viewBox="0 0 120 120" className={styles.healthRing}>
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                stroke="var(--color-bg-secondary)"
                strokeWidth="10"
              />
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                stroke={`var(--color-${getScoreColor(healthScore)})`}
                strokeWidth="10"
                strokeLinecap="round"
                strokeDasharray={`${healthScore * 3.14} 314`}
                transform="rotate(-90 60 60)"
                className={styles.healthRingProgress}
              />
            </svg>
            <div className={styles.healthScoreInner}>
              <span className={styles.healthScoreValue}>{healthScore}</span>
              <span className={styles.healthScoreLabel}>{getScoreLabel(healthScore)}</span>
            </div>
          </div>
          <div className={styles.healthInfo}>
            <h2>Financial Health Score</h2>
            <p>Based on your spending patterns, budget adherence, and savings rate</p>
            <div className={styles.healthMetrics}>
              <div className={styles.healthMetric}>
                <TrendingUp size={18} />
                <span>Savings Rate: {summary?.savings_rate?.toFixed(1)}%</span>
              </div>
              <div className={styles.healthMetric}>
                <Target size={18} />
                <span>Budgets On Track: {(summary?.total_budgets || 0) - (summary?.budgets_exceeded || 0)}/{summary?.total_budgets || 0}</span>
              </div>
            </div>
          </div>
        </div>

        <div className={styles.summaryCards}>
          <div className={styles.summaryCard}>
            <TrendingUp size={24} className={styles.summaryIcon} data-variant="success" />
            <div className={styles.summaryContent}>
              <span className={styles.summaryValue}>{formatCurrency(summary?.total_income || 0)}</span>
              <span className={styles.summaryLabel}>Total Income</span>
            </div>
          </div>
          <div className={styles.summaryCard}>
            <TrendingDown size={24} className={styles.summaryIcon} data-variant="danger" />
            <div className={styles.summaryContent}>
              <span className={styles.summaryValue}>{formatCurrency(summary?.total_expenses || 0)}</span>
              <span className={styles.summaryLabel}>Total Expenses</span>
            </div>
          </div>
          <div className={styles.summaryCard}>
            <Shield size={24} className={styles.summaryIcon} data-variant="accent" />
            <div className={styles.summaryContent}>
              <span className={styles.summaryValue}>{formatCurrency(summary?.net_savings || 0)}</span>
              <span className={styles.summaryLabel}>Net Savings</span>
            </div>
          </div>
        </div>
      </section>

      {/* Insights Grid */}
      <section className={styles.insightsSection}>
        {/* Warnings & Alerts */}
        {warningInsights.length > 0 && (
          <div className={styles.insightGroup}>
            <h3 className={styles.groupTitle}>
              <AlertTriangle size={20} />
              Warnings & Alerts
            </h3>
            <div className={styles.insightsList}>
              {warningInsights.map((insight, index) => (
                <div 
                  key={insight.id} 
                  className={styles.insightCard}
                  data-type={insight.type}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  <div className={styles.insightHeader}>
                    <AlertTriangle size={18} />
                    <span className={styles.insightCategory}>{insight.category}</span>
                    <span className={styles.insightPriority} data-priority={insight.priority}>
                      {insight.priority}
                    </span>
                  </div>
                  <h4 className={styles.insightTitle}>{insight.title}</h4>
                  <p className={styles.insightMessage}>{insight.message}</p>
                  {insight.action && (
                    <button className={styles.insightAction}>
                      <Zap size={14} />
                      {insight.action}
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Positive Insights */}
        {positiveInsights.length > 0 && (
          <div className={styles.insightGroup}>
            <h3 className={styles.groupTitle}>
              <CheckCircle size={20} />
              Positive Highlights
            </h3>
            <div className={styles.insightsList}>
              {positiveInsights.map((insight, index) => (
                <div 
                  key={insight.id} 
                  className={styles.insightCard}
                  data-type={insight.type}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  <div className={styles.insightHeader}>
                    <CheckCircle size={18} />
                    <span className={styles.insightCategory}>{insight.category}</span>
                  </div>
                  <h4 className={styles.insightTitle}>{insight.title}</h4>
                  <p className={styles.insightMessage}>{insight.message}</p>
                  {insight.action && (
                    <button className={styles.insightAction}>
                      <Zap size={14} />
                      {insight.action}
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Info Insights */}
        {infoInsights.length > 0 && (
          <div className={styles.insightGroup}>
            <h3 className={styles.groupTitle}>
              <Info size={20} />
              Information
            </h3>
            <div className={styles.insightsList}>
              {infoInsights.map((insight, index) => (
                <div 
                  key={insight.id} 
                  className={styles.insightCard}
                  data-type={insight.type}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  <div className={styles.insightHeader}>
                    <Info size={18} />
                    <span className={styles.insightCategory}>{insight.category}</span>
                  </div>
                  <h4 className={styles.insightTitle}>{insight.title}</h4>
                  <p className={styles.insightMessage}>{insight.message}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Anomalies Section */}
      {anomalies.length > 0 && (
        <section className={styles.anomaliesSection}>
          <h3 className={styles.sectionTitle}>
            <Shield size={20} />
            Unusual Activity Detected
          </h3>
          <div className={styles.anomaliesList}>
            {anomalies.map((anomaly, index) => (
              <div 
                key={anomaly.transaction_id} 
                className={styles.anomalyCard}
                style={{ '--index': index } as React.CSSProperties}
              >
                <div className={styles.anomalyHeader}>
                  <span className={styles.anomalyMerchant}>{anomaly.merchant}</span>
                  <span className={styles.anomalyRisk} data-level={anomaly.risk_score > 50 ? 'high' : 'medium'}>
                    Risk: {anomaly.risk_score}%
                  </span>
                </div>
                <p className={styles.anomalyDescription}>{anomaly.description}</p>
                <div className={styles.anomalyDetails}>
                  <span className={styles.anomalyAmount}>{formatCurrency(anomaly.amount)}</span>
                  <span className={styles.anomalyDate}>{new Date(anomaly.date).toLocaleDateString()}</span>
                </div>
                <div className={styles.anomalyFlags}>
                  {anomaly.flags.map(flag => (
                    <span key={flag} className={styles.anomalyFlag}>
                      {flag.replace('_', ' ')}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
