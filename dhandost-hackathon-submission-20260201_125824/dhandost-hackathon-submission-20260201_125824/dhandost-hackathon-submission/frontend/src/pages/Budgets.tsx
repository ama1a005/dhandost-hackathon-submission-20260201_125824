import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { Plus, Edit2, Trash2, X, TrendingUp, AlertTriangle, CheckCircle } from 'lucide-react';
import styles from './Budgets.module.css';

const CATEGORIES = [
  'groceries', 'dining', 'transportation', 'utilities', 'entertainment',
  'shopping', 'healthcare', 'education', 'housing', 'subscriptions',
  'investments', 'personal_care', 'other'
];

export function Budgets() {
  const queryClient = useQueryClient();
  const [showAddModal, setShowAddModal] = useState(false);
  const [showAdaptModal, setShowAdaptModal] = useState(false);

  const { data: trackingData } = useQuery({
    queryKey: ['budgetTracking'],
    queryFn: () => api.getBudgetTracking(),
  });

  const createMutation = useMutation({
    mutationFn: (budget: { category: string; amount: number; period: 'weekly' | 'monthly' | 'yearly' }) => 
      api.createBudget(budget),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['budgetTracking'] });
      queryClient.invalidateQueries({ queryKey: ['budgets'] });
      setShowAddModal(false);
    }
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteBudget(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['budgetTracking'] });
      queryClient.invalidateQueries({ queryKey: ['budgets'] });
    }
  });

  const tracking = trackingData?.data?.tracking || [];
  const summary = trackingData?.data?.summary;

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 0,
    }).format(value);
  };

  const getStatusInfo = (status: string) => {
    switch (status) {
      case 'exceeded':
        return { label: 'Exceeded', icon: AlertTriangle, color: 'danger' };
      case 'warning':
        return { label: 'Warning', icon: AlertTriangle, color: 'warning' };
      case 'moderate':
        return { label: 'Moderate', icon: TrendingUp, color: 'accent' };
      default:
        return { label: 'On Track', icon: CheckCircle, color: 'success' };
    }
  };

  const handleCreateBudget = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    createMutation.mutate({
      category: formData.get('category') as string,
      amount: parseFloat(formData.get('amount') as string),
      period: formData.get('period') as 'weekly' | 'monthly' | 'yearly',
    });
  };

  return (
    <div className={styles.page}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h2 className={styles.title}>Budget Management</h2>
          <p className={styles.subtitle}>Track and manage your spending limits</p>
        </div>
        <div className={styles.headerActions}>
          <button className={styles.adaptButton} onClick={() => setShowAdaptModal(true)}>
            <TrendingUp size={18} />
            Adapt to Income
          </button>
          <button className={styles.addButton} onClick={() => setShowAddModal(true)}>
            <Plus size={18} />
            New Budget
          </button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className={styles.summaryGrid}>
        <div className={styles.summaryCard}>
          <span className={styles.summaryLabel}>Total Budget</span>
          <span className={styles.summaryValue}>{formatCurrency(summary?.total_budget || 0)}</span>
        </div>
        <div className={styles.summaryCard}>
          <span className={styles.summaryLabel}>Total Spent</span>
          <span className={styles.summaryValue}>{formatCurrency(summary?.total_spent || 0)}</span>
        </div>
        <div className={styles.summaryCard}>
          <span className={styles.summaryLabel}>Remaining</span>
          <span className={styles.summaryValue} data-positive={(summary?.total_remaining || 0) >= 0}>
            {formatCurrency(summary?.total_remaining || 0)}
          </span>
        </div>
        <div className={styles.summaryCard}>
          <span className={styles.summaryLabel}>Overall Progress</span>
          <div className={styles.summaryProgress}>
            <div 
              className={styles.summaryProgressBar}
              style={{ width: `${Math.min(summary?.overall_percentage || 0, 100)}%` }}
              data-exceeded={(summary?.overall_percentage || 0) > 100}
            />
          </div>
          <span className={styles.summaryPercent}>{summary?.overall_percentage?.toFixed(1)}%</span>
        </div>
      </div>

      {/* Budget Cards */}
      <div className={styles.budgetGrid}>
        {tracking.map((budget, index) => {
          const statusInfo = getStatusInfo(budget.status);
          const StatusIcon = statusInfo.icon;
          
          return (
            <div 
              key={budget.budget_id} 
              className={styles.budgetCard}
              data-status={budget.status}
              style={{ '--index': index } as React.CSSProperties}
            >
              <div className={styles.budgetHeader}>
                <h3 className={styles.budgetCategory}>
                  {budget.category.charAt(0).toUpperCase() + budget.category.slice(1).replace('_', ' ')}
                </h3>
                <div className={styles.budgetActions}>
                  <button className={styles.budgetAction} aria-label="Edit">
                    <Edit2 size={16} />
                  </button>
                  <button 
                    className={styles.budgetAction} 
                    onClick={() => deleteMutation.mutate(budget.budget_id)}
                    aria-label="Delete"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              </div>

              <div className={styles.budgetAmounts}>
                <div className={styles.budgetSpent}>
                  <span className={styles.amountLabel}>Spent</span>
                  <span className={styles.amountValue}>{formatCurrency(budget.spent)}</span>
                </div>
                <div className={styles.budgetLimit}>
                  <span className={styles.amountLabel}>Budget</span>
                  <span className={styles.amountValue}>{formatCurrency(budget.budget)}</span>
                </div>
              </div>

              <div className={styles.budgetProgress}>
                <div 
                  className={styles.budgetProgressBar}
                  style={{ width: `${Math.min(budget.percentage, 100)}%` }}
                  data-status={budget.status}
                />
              </div>

              <div className={styles.budgetFooter}>
                <div className={styles.budgetStatus} data-color={statusInfo.color}>
                  <StatusIcon size={14} />
                  <span>{statusInfo.label}</span>
                </div>
                <span className={styles.budgetRemaining} data-negative={budget.remaining < 0}>
                  {budget.remaining >= 0 ? `${formatCurrency(budget.remaining)} left` : `${formatCurrency(Math.abs(budget.remaining))} over`}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Add Budget Modal */}
      {showAddModal && (
        <div className={styles.modalOverlay} onClick={() => setShowAddModal(false)}>
          <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <h3>Create New Budget</h3>
              <button className={styles.modalClose} onClick={() => setShowAddModal(false)}>
                <X size={20} />
              </button>
            </div>
            
            <form onSubmit={handleCreateBudget} className={styles.form}>
              <div className={styles.formGroup}>
                <label>Category</label>
                <select name="category" required>
                  {CATEGORIES.map(cat => (
                    <option key={cat} value={cat}>
                      {cat.charAt(0).toUpperCase() + cat.slice(1).replace('_', ' ')}
                    </option>
                  ))}
                </select>
              </div>

              <div className={styles.formGroup}>
                <label>Budget Amount</label>
                <input 
                  type="number" 
                  name="amount" 
                  step="0.01" 
                  min="0" 
                  required 
                  placeholder="Enter budget limit"
                />
              </div>

              <div className={styles.formGroup}>
                <label>Period</label>
                <select name="period" required>
                  <option value="monthly">Monthly</option>
                  <option value="weekly">Weekly</option>
                  <option value="yearly">Yearly</option>
                </select>
              </div>

              <div className={styles.formActions}>
                <button type="button" className={styles.cancelButton} onClick={() => setShowAddModal(false)}>
                  Cancel
                </button>
                <button type="submit" className={styles.submitButton} disabled={createMutation.isPending}>
                  {createMutation.isPending ? 'Creating...' : 'Create Budget'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Adapt Budget Modal */}
      {showAdaptModal && (
        <div className={styles.modalOverlay} onClick={() => setShowAdaptModal(false)}>
          <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <h3>Adapt Budgets to Income Change</h3>
              <button className={styles.modalClose} onClick={() => setShowAdaptModal(false)}>
                <X size={20} />
              </button>
            </div>
            
            <form className={styles.form} onSubmit={(e) => {
              e.preventDefault();
              // TODO: Handle adapt logic with form data
              setShowAdaptModal(false);
            }}>
              <p className={styles.formDescription}>
                Automatically adjust all your budgets based on income changes.
              </p>
              
              <div className={styles.formRow}>
                <div className={styles.formGroup}>
                  <label>Previous Income</label>
                  <input type="number" name="old_income" placeholder="4500" required />
                </div>
                <div className={styles.formGroup}>
                  <label>New Income</label>
                  <input type="number" name="new_income" placeholder="5000" required />
                </div>
              </div>

              <div className={styles.formActions}>
                <button type="button" className={styles.cancelButton} onClick={() => setShowAdaptModal(false)}>
                  Cancel
                </button>
                <button type="submit" className={styles.submitButton}>
                  Adapt Budgets
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
