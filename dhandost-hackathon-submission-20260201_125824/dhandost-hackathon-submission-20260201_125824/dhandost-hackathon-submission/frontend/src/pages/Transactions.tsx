import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import type { Transaction } from '../services/api';
import {
  Plus,
  Search,
  Filter,
  ArrowUpRight,
  ArrowDownRight,
  Edit2,
  Trash2,
  X
} from 'lucide-react';
import { format } from 'date-fns';
import styles from './Transactions.module.css';

const CATEGORIES = [
  'groceries', 'dining', 'transportation', 'utilities', 'entertainment',
  'shopping', 'healthcare', 'education', 'housing', 'income', 'transfer',
  'subscriptions', 'investments', 'personal_care', 'other'
];

export function Transactions() {
  const queryClient = useQueryClient();
  const [searchQuery, setSearchQuery] = useState('');
  const [filterCategory, setFilterCategory] = useState('');
  const [filterType, setFilterType] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  const [_editingTransaction, setEditingTransaction] = useState<Transaction | null>(null);

  const { data: transactionsData, isLoading } = useQuery({
    queryKey: ['transactions', filterCategory, filterType],
    queryFn: () => api.getTransactions({
      category: filterCategory || undefined,
      type: filterType || undefined,
      limit: 100
    }),
  });

  const createMutation = useMutation({
    mutationFn: (transaction: Partial<Transaction>) => api.createTransaction(transaction),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['transactions'] });
      queryClient.invalidateQueries({ queryKey: ['transactionSummary'] });
      setShowAddModal(false);
      setFormError(null);
    }
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteTransaction(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['transactions'] });
      queryClient.invalidateQueries({ queryKey: ['transactionSummary'] });
    }
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Transaction> }) => 
      api.updateTransaction(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['transactions'] });
      queryClient.invalidateQueries({ queryKey: ['transactionSummary'] });
      setEditingTransaction(null);
      setShowAddModal(false);
    }
  });

  const handleDelete = (id: string) => {
    if (window.confirm('Are you sure you want to delete this transaction?')) {
      deleteMutation.mutate(id);
    }
  };

  const handleEdit = (transaction: Transaction) => {
    setEditingTransaction(transaction);
    setShowAddModal(true);
  };

  const transactions = transactionsData?.data || [];

  const filteredTransactions = transactions.filter(t => {
    if (!searchQuery) return true;
    const query = searchQuery.toLowerCase();
    return (
      t.description?.toLowerCase().includes(query) ||
      t.merchant?.toLowerCase().includes(query) ||
      t.category?.toLowerCase().includes(query)
    );
  });

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
    }).format(value);
  };

  const handleSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);

    // Validation
    const amountVal = parseFloat(formData.get('amount') as string);
    const descVal = formData.get('description') as string;

    if (isNaN(amountVal) || amountVal <= 0) {
      setFormError('Please enter a valid amount greater than 0.');
      return;
    }
    if (!descVal || descVal.trim() === '') {
      setFormError('Description is required.');
      return;
    }

    setFormError(null);

    const transaction = {
      amount: amountVal,
      description: descVal,
      merchant: formData.get('merchant') as string,
      category: formData.get('category') as string,
      transaction_type: formData.get('transaction_type') as 'income' | 'expense',
      date: formData.get('date') as string || new Date().toISOString(),
    };

    if (_editingTransaction) {
      // Update existing transaction
      updateMutation.mutate({
        id: _editingTransaction.transaction_id,
        data: transaction
      });
    } else {
      // Create new transaction
      createMutation.mutate(transaction);
    }
  };

  return (
    <div className={styles.page}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h2 className={styles.title}>All Transactions</h2>
          <p className={styles.subtitle}>{filteredTransactions.length} transactions</p>
        </div>
        <button className={styles.addButton} onClick={() => {
          setEditingTransaction(null);
          setShowAddModal(true);
        }}>
          <Plus size={18} />
          Add Transaction
        </button>
      </div>

      {/* Filters */}
      <div className={styles.filters}>
        <div className={styles.searchWrapper}>
          <Search size={18} className={styles.searchIcon} />
          <input
            type="text"
            placeholder="Search transactions..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className={styles.searchInput}
          />
        </div>

        <div className={styles.filterGroup}>
          <Filter size={18} />
          <select
            value={filterCategory}
            onChange={(e) => setFilterCategory(e.target.value)}
            className={styles.filterSelect}
          >
            <option value="">All Categories</option>
            {CATEGORIES.map(cat => (
              <option key={cat} value={cat}>
                {cat.charAt(0).toUpperCase() + cat.slice(1).replace('_', ' ')}
              </option>
            ))}
          </select>

          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className={styles.filterSelect}
          >
            <option value="">All Types</option>
            <option value="income">Income</option>
            <option value="expense">Expense</option>
          </select>
        </div>
      </div>

      {/* Transactions List */}
      <div className={styles.listContainer}>
        {isLoading ? (
          <div className={styles.loading}>Loading transactions...</div>
        ) : filteredTransactions.length === 0 ? (
          <div className={styles.empty}>
            <p>No transactions found</p>
          </div>
        ) : (
          <div className={styles.list}>
            {filteredTransactions.map((transaction, index) => (
              <div
                key={transaction.transaction_id}
                className={styles.transactionItem}
                style={{ '--index': index } as React.CSSProperties}
              >
                <div className={styles.transactionIcon} data-type={transaction.transaction_type}>
                  {transaction.transaction_type === 'income' ? (
                    <ArrowDownRight size={18} />
                  ) : (
                    <ArrowUpRight size={18} />
                  )}
                </div>

                <div className={styles.transactionMain}>
                  <span className={styles.transactionDescription}>
                    {transaction.description}
                  </span>
                  <span className={styles.transactionMerchant}>
                    {transaction.merchant}
                  </span>
                </div>

                <div className={styles.transactionCategory}>
                  <span className={styles.categoryBadge}>
                    {transaction.category?.replace('_', ' ')}
                  </span>
                </div>

                <div className={styles.transactionDate}>
                  {format(new Date(transaction.date), 'MMM d, yyyy')}
                </div>

                <div className={styles.transactionAmount} data-type={transaction.transaction_type}>
                  {transaction.transaction_type === 'income' ? '+' : '-'}
                  {formatCurrency(transaction.amount)}
                </div>

                <div className={styles.transactionActions}>
                  <button
                    className={styles.actionButton}
                    onClick={() => handleEdit(transaction)}
                    aria-label="Edit"
                  >
                    <Edit2 size={16} />
                  </button>
                  <button
                    className={styles.actionButton}
                    onClick={() => handleDelete(transaction.transaction_id)}
                    aria-label="Delete"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Add Transaction Modal */}
      {showAddModal && (
        <div className={styles.modalOverlay} onClick={() => setShowAddModal(false)}>
          <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <h3>{_editingTransaction ? 'Edit Transaction' : 'Add Transaction'}</h3>
              <button
                className={styles.modalClose}
                onClick={() => {
                  setShowAddModal(false);
                  setEditingTransaction(null);
                }}
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSubmit} className={styles.form}>
              {formError && (
                <div style={{
                  padding: 'var(--space-3)',
                  background: 'var(--color-danger-light)',
                  color: 'var(--color-danger)',
                  borderRadius: 'var(--radius-md)',
                  fontSize: 'var(--text-sm)',
                  marginBottom: 'var(--space-2)'
                }}>
                  {formError}
                </div>
              )}
              <div className={styles.formRow}>
                <div className={styles.formGroup}>
                  <label>Type</label>
                  <select name="transaction_type" required defaultValue={_editingTransaction?.transaction_type || 'expense'}>
                    <option value="expense">Expense</option>
                    <option value="income">Income</option>
                  </select>
                </div>
                <div className={styles.formGroup}>
                  <label>Amount</label>
                  <input
                    type="number"
                    name="amount"
                    step="0.01"
                    min="0"
                    required
                    placeholder="0.00"
                    defaultValue={_editingTransaction?.amount || ''}
                  />
                </div>
              </div>

              <div className={styles.formGroup}>
                <label>Description</label>
                <input
                  type="text"
                  name="description"
                  required
                  placeholder="What was this for?"
                  defaultValue={_editingTransaction?.description || ''}
                />
              </div>

              <div className={styles.formGroup}>
                <label>Merchant</label>
                <input
                  type="text"
                  name="merchant"
                  placeholder="Where did you spend?"
                  defaultValue={_editingTransaction?.merchant || ''}
                />
              </div>

              <div className={styles.formRow}>
                <div className={styles.formGroup}>
                  <label>Category</label>
                  <select name="category" required defaultValue={_editingTransaction?.category || 'other'}>
                    {CATEGORIES.map(cat => (
                      <option key={cat} value={cat}>
                        {cat.charAt(0).toUpperCase() + cat.slice(1).replace('_', ' ')}
                      </option>
                    ))}
                  </select>
                </div>
                <div className={styles.formGroup}>
                  <label>Date</label>
                  <input
                    type="date"
                    name="date"
                    defaultValue={_editingTransaction?.date ? new Date(_editingTransaction.date).toISOString().split('T')[0] : new Date().toISOString().split('T')[0]}
                  />
                </div>
              </div>

              <div className={styles.formActions}>
                <button
                  type="button"
                  className={styles.cancelButton}
                  onClick={() => {
                    setShowAddModal(false);
                    setEditingTransaction(null);
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className={styles.submitButton}
                  disabled={createMutation.isPending || updateMutation.isPending}
                >
                  {_editingTransaction 
                    ? (updateMutation.isPending ? 'Updating...' : 'Update Transaction')
                    : (createMutation.isPending ? 'Adding...' : 'Add Transaction')
                  }
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
