import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { 
  Plus, 
  Users, 
  ArrowUpRight, 
  ArrowDownRight,
  Check,
  X,
  IndianRupee,
  AlertCircle,
  CheckCircle,
  History
} from 'lucide-react';
import { format } from 'date-fns';
import styles from './Splits.module.css';

export function Splits() {
  const queryClient = useQueryClient();
  const [showAddModal, setShowAddModal] = useState(false);
  const [participants, setParticipants] = useState<string[]>(['']);
  const [showSettled, setShowSettled] = useState(false);
  const [notification, setNotification] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [splitType, setSplitType] = useState<'equal' | 'percentage' | 'exact'>('equal');
  const [percentages, setPercentages] = useState<Record<string, number>>({});
  const [exactAmounts, setExactAmounts] = useState<Record<string, number>>({});
  const [paidBy, setPaidBy] = useState<string>('Me');

  const { data: splitsData, isLoading: splitsLoading, error: splitsError } = useQuery({
    queryKey: ['splits'],
    queryFn: () => api.getSplits(),
  });

  const { data: balancesData } = useQuery({
    queryKey: ['splitBalances'],
    queryFn: () => api.getSplitBalances(),
  });

  const createMutation = useMutation({
    mutationFn: (split: { 
      total_amount: number; 
      description: string; 
      participants: string[];
      paid_by: string;
      split_type?: 'equal' | 'percentage' | 'exact';
      percentages?: Record<string, number>;
      exact_amounts?: Record<string, number>;
    }) => api.createSplit(split),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['splits'] });
      queryClient.invalidateQueries({ queryKey: ['splitBalances'] });
      setShowAddModal(false);
      setParticipants(['']);
      setSplitType('equal');
      setPercentages({});
      setExactAmounts({});
      setPaidBy('Me');
      showNotification('success', 'Split created successfully!');
    },
    onError: (error: any) => {
      showNotification('error', error?.message || 'Failed to create split. Please try again.');
    }
  });

  const settleMutation = useMutation({
    mutationFn: (splitId: string) => api.settleSplit(splitId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['splits'] });
      queryClient.invalidateQueries({ queryKey: ['splitBalances'] });
      showNotification('success', 'Split settled successfully!');
    },
    onError: (error: any) => {
      showNotification('error', error?.message || 'Failed to settle split. Please try again.');
    }
  });

  const splits = splitsData?.data || [];
  const balances = balancesData?.data;
  const activeSplits = splits.filter(s => s.status === 'pending');
  const settledSplits = splits.filter(s => s.status === 'settled');

  const showNotification = (type: 'success' | 'error', message: string) => {
    setNotification({ type, message });
    setTimeout(() => setNotification(null), 5000);
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
    }).format(value);
  };

  const addParticipant = () => {
    setParticipants([...participants, '']);
  };

  const removeParticipant = (index: number) => {
    setParticipants(participants.filter((_, i) => i !== index));
  };

  const updateParticipant = (index: number, value: string) => {
    const updated = [...participants];
    const oldValue = updated[index];
    updated[index] = value;
    setParticipants(updated);

    // Update percentages/exact amounts when participant name changes
    if (oldValue && value && oldValue !== value) {
      if (splitType === 'percentage' && percentages[oldValue] !== undefined) {
        const newPercentages = { ...percentages };
        newPercentages[value] = newPercentages[oldValue];
        delete newPercentages[oldValue];
        setPercentages(newPercentages);
      }
      if (splitType === 'exact' && exactAmounts[oldValue] !== undefined) {
        const newExact = { ...exactAmounts };
        newExact[value] = newExact[oldValue];
        delete newExact[oldValue];
        setExactAmounts(newExact);
      }
    }
  };

  const updatePercentage = (participant: string, value: number) => {
    setPercentages({ ...percentages, [participant]: value });
  };

  const updateExactAmount = (participant: string, value: number) => {
    setExactAmounts({ ...exactAmounts, [participant]: value });
  };

  const getCalculatedShare = (participant: string, totalAmount: number) => {
    const allParticipants = ['Me', ...participants.filter(p => p.trim())];
    
    if (splitType === 'equal') {
      return totalAmount / allParticipants.length;
    } else if (splitType === 'percentage') {
      return (totalAmount * (percentages[participant] || 0)) / 100;
    } else if (splitType === 'exact') {
      return exactAmounts[participant] || 0;
    }
    return 0;
  };

  const handleCreateSplit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    const validParticipants = participants.filter(p => p.trim() !== '');
    
    if (validParticipants.length === 0) {
      showNotification('error', 'Please add at least one participant');
      return;
    }
    
    const amount = parseFloat(formData.get('amount') as string);
    if (amount <= 0) {
      showNotification('error', 'Amount must be greater than 0');
      return;
    }

    const allParticipants = ['Me', ...validParticipants];

    // Validate split type specific requirements
    if (splitType === 'percentage') {
      const totalPercentage = allParticipants.reduce((sum, p) => sum + (percentages[p] || 0), 0);
      if (Math.abs(totalPercentage - 100) > 0.01) {
        showNotification('error', 'Percentages must add up to 100%');
        return;
      }
    } else if (splitType === 'exact') {
      const totalExact = allParticipants.reduce((sum, p) => sum + (exactAmounts[p] || 0), 0);
      if (Math.abs(totalExact - amount) > 0.01) {
        showNotification('error', `Exact amounts must add up to ${amount.toFixed(2)}`);
        return;
      }
    }
    
    // Validate that paid_by is in participants list
    if (!allParticipants.includes(paidBy)) {
      showNotification('error', 'The person who paid must be in the participants list');
      return;
    }
    
    createMutation.mutate({
      description: formData.get('description') as string,
      total_amount: amount,
      participants: allParticipants,
      paid_by: paidBy,
      split_type: splitType,
      ...(splitType === 'percentage' && { percentages }),
      ...(splitType === 'exact' && { exact_amounts: exactAmounts }),
    });
  };

  return (
    <div className={styles.page}>
      {/* Notification Toast */}
      {notification && (
        <div className={`${styles.notification} ${styles[notification.type]}`}>
          {notification.type === 'success' ? <CheckCircle size={20} /> : <AlertCircle size={20} />}
          <span>{notification.message}</span>
          <button onClick={() => setNotification(null)} className={styles.notificationClose}>
            <X size={16} />
          </button>
        </div>
      )}

      {/* Header */}
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h2 className={styles.title}>Split Payments</h2>
          <p className={styles.subtitle}>Manage shared expenses with friends</p>
        </div>
        <button className={styles.addButton} onClick={() => setShowAddModal(true)}>
          <Plus size={18} />
          New Split
        </button>
      </div>

      {/* Balance Summary */}
      <div className={styles.balanceCards}>
        <div className={styles.balanceCard} data-type="positive">
          <div className={styles.balanceIcon}>
            <ArrowDownRight size={24} />
          </div>
          <div className={styles.balanceContent}>
            <span className={styles.balanceLabel}>Owed to You</span>
            <span className={styles.balanceValue}>{formatCurrency(balances?.summary?.total_owed_to_me || 0)}</span>
          </div>
        </div>

        <div className={styles.balanceCard} data-type="negative">
          <div className={styles.balanceIcon}>
            <ArrowUpRight size={24} />
          </div>
          <div className={styles.balanceContent}>
            <span className={styles.balanceLabel}>You Owe</span>
            <span className={styles.balanceValue}>{formatCurrency(balances?.summary?.total_i_owe || 0)}</span>
          </div>
        </div>

        <div className={styles.balanceCard} data-type="net">
          <div className={styles.balanceIcon}>
            <IndianRupee size={24} />
          </div>
          <div className={styles.balanceContent}>
            <span className={styles.balanceLabel}>Net Position</span>
            <span 
              className={styles.balanceValue} 
              data-positive={(balances?.summary?.net_position || 0) >= 0}
            >
              {(balances?.summary?.net_position || 0) >= 0 ? '+' : ''}
              {formatCurrency(balances?.summary?.net_position || 0)}
            </span>
          </div>
        </div>
      </div>

      {/* Outstanding Balances */}
      <div className={styles.outstandingSection}>
        <div className={styles.outstandingColumn}>
          <h3 className={styles.columnTitle}>
            <ArrowDownRight size={18} />
            People Owe You
          </h3>
          {balances?.owed_to_me?.length === 0 ? (
            <p className={styles.emptyMessage}>No outstanding balances</p>
          ) : (
            <div className={styles.personList}>
              {balances?.owed_to_me?.map((item, index) => (
                <div 
                  key={index} 
                  className={styles.personItem}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  <div className={styles.personAvatar}>{item.from.charAt(0)}</div>
                  <div className={styles.personInfo}>
                    <span className={styles.personName}>{item.from}</span>
                    <span className={styles.personDesc}>{item.description}</span>
                  </div>
                  <span className={styles.personAmount} data-positive>
                    +{formatCurrency(item.amount)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className={styles.outstandingColumn}>
          <h3 className={styles.columnTitle}>
            <ArrowUpRight size={18} />
            You Owe
          </h3>
          {balances?.i_owe?.length === 0 ? (
            <p className={styles.emptyMessage}>No outstanding debts</p>
          ) : (
            <div className={styles.personList}>
              {balances?.i_owe?.map((item, index) => (
                <div 
                  key={index} 
                  className={styles.personItem}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  <div className={styles.personAvatar}>{item.to.charAt(0)}</div>
                  <div className={styles.personInfo}>
                    <span className={styles.personName}>{item.to}</span>
                    <span className={styles.personDesc}>{item.description}</span>
                  </div>
                  <span className={styles.personAmount} data-negative>
                    -{formatCurrency(item.amount)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Active Splits */}
      <div className={styles.splitsSection}>
        <div className={styles.sectionHeader}>
          <h3 className={styles.sectionTitle}>
            {showSettled ? 'Settled Splits' : 'Active Splits'}
          </h3>
          <button 
            className={styles.toggleButton}
            onClick={() => setShowSettled(!showSettled)}
          >
            <History size={16} />
            {showSettled ? 'Show Active' : 'View History'}
          </button>
        </div>

        {splitsLoading ? (
          <div className={styles.loadingState}>
            <div className={styles.spinner} />
            <p>Loading splits...</p>
          </div>
        ) : splitsError ? (
          <div className={styles.errorState}>
            <AlertCircle size={48} />
            <p>Failed to load splits</p>
            <button onClick={() => queryClient.invalidateQueries({ queryKey: ['splits'] })}>
              Try Again
            </button>
          </div>
        ) : (
          <div className={styles.splitsList}>
            {(showSettled ? settledSplits : activeSplits).length === 0 ? (
              <div className={styles.emptyState}>
                <Users size={48} />
                <h4>{showSettled ? 'No settled splits yet' : 'No active splits'}</h4>
                <p>
                  {showSettled 
                    ? 'Settled splits will appear here once you mark them as complete'
                    : 'Create a new split to start sharing expenses with friends'}
                </p>
                {!showSettled && (
                  <button className={styles.emptyStateButton} onClick={() => setShowAddModal(true)}>
                    <Plus size={18} />
                    Create Your First Split
                  </button>
                )}
              </div>
            ) : (
              (showSettled ? settledSplits : activeSplits).map((split, index) => (
                <div 
                  key={split.split_id} 
                  className={styles.splitCard}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  <div className={styles.splitHeader}>
                    <div className={styles.splitInfo}>
                      <h4 className={styles.splitDescription}>{split.description}</h4>
                      <span className={styles.splitDate}>
                        {format(new Date(split.created_at), 'MMM d, yyyy')}
                      </span>
                    </div>
                    <span className={styles.splitTotal}>{formatCurrency(split.total_amount)}</span>
                  </div>

                  <div className={styles.splitParticipants}>
                    <Users size={16} />
                    <span>{split.participants.length} participants</span>
                  </div>

                  <div className={styles.splitShares}>
                    {Object.entries(split.shares).map(([person, amount]) => (
                      <div key={person} className={styles.shareItem}>
                        <div className={styles.shareAvatar}>{person.charAt(0)}</div>
                        <span className={styles.shareName}>{person}</span>
                        <span className={styles.shareAmount}>{formatCurrency(amount as number)}</span>
                      </div>
                    ))}
                  </div>

                  <div className={styles.splitActions}>
                    {!showSettled ? (
                      <button 
                        className={styles.settleButton}
                        onClick={() => settleMutation.mutate(split.split_id)}
                        disabled={settleMutation.isPending}
                      >
                        <Check size={16} />
                        {settleMutation.isPending ? 'Settling...' : 'Mark as Settled'}
                      </button>
                    ) : (
                      <div className={styles.settledBadge}>
                        <CheckCircle size={16} />
                        <span>Settled on {format(new Date(split.settled_at || split.created_at), 'MMM d, yyyy')}</span>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </div>

      {/* Add Split Modal */}
      {showAddModal && (
        <div className={styles.modalOverlay} onClick={() => setShowAddModal(false)}>
          <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <h3>Create New Split</h3>
              <button className={styles.modalClose} onClick={() => setShowAddModal(false)}>
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleCreateSplit} className={styles.form}>
              <div className={styles.formGroup}>
                <label>Description</label>
                <input 
                  type="text" 
                  name="description" 
                  required 
                  placeholder="What is this split for?"
                />
              </div>

              <div className={styles.formGroup}>
                <label>Total Amount</label>
                <input 
                  type="number" 
                  name="amount" 
                  step="0.01" 
                  min="0" 
                  required 
                  placeholder="0.00"
                />
              </div>

              <div className={styles.formGroup}>
                <label>Paid By</label>
                <select 
                  value={paidBy}
                  onChange={(e) => setPaidBy(e.target.value)}
                  className={styles.paidBySelect}
                  required
                >
                  <option value="Me">Me (You)</option>
                  {participants
                    .filter(p => p.trim() !== '')
                    .map((participant, index) => (
                      <option key={index} value={participant}>
                        {participant}
                      </option>
                    ))}
                </select>
                <p className={styles.splitTypeHint}>
                  Who paid the full amount upfront?
                </p>
              </div>

              <div className={styles.formGroup}>
                <label>Split Type</label>
                <div className={styles.splitTypeButtons}>
                  <button
                    type="button"
                    className={`${styles.splitTypeButton} ${splitType === 'equal' ? styles.active : ''}`}
                    onClick={() => setSplitType('equal')}
                  >
                    Equal Split
                  </button>
                  <button
                    type="button"
                    className={`${styles.splitTypeButton} ${splitType === 'percentage' ? styles.active : ''}`}
                    onClick={() => setSplitType('percentage')}
                  >
                    By Percentage
                  </button>
                  <button
                    type="button"
                    className={`${styles.splitTypeButton} ${splitType === 'exact' ? styles.active : ''}`}
                    onClick={() => setSplitType('exact')}
                  >
                    Exact Amounts
                  </button>
                </div>
                <p className={styles.splitTypeHint}>
                  {splitType === 'equal' && 'Amount will be divided equally among all participants'}
                  {splitType === 'percentage' && 'Specify what percentage each person pays (must total 100%)'}
                  {splitType === 'exact' && 'Enter the exact amount each person should pay'}
                </p>
              </div>

              <div className={styles.formGroup}>
                <label>Participants (besides you)</label>
                <div className={styles.participantsList}>
                  {/* Your share */}
                  <div className={styles.participantRow}>
                    <div className={styles.participantInput}>
                      <input
                        type="text"
                        value="Me (You)"
                        disabled
                        className={styles.disabledInput}
                      />
                    </div>
                    {splitType === 'percentage' && (
                      <input
                        type="number"
                        step="0.01"
                        min="0"
                        max="100"
                        placeholder="0"
                        value={percentages['Me'] || ''}
                        onChange={(e) => updatePercentage('Me', parseFloat(e.target.value) || 0)}
                        className={styles.amountInput}
                      />
                    )}
                    {splitType === 'exact' && (
                      <input
                        type="number"
                        step="0.01"
                        min="0"
                        placeholder="0.00"
                        value={exactAmounts['Me'] || ''}
                        onChange={(e) => updateExactAmount('Me', parseFloat(e.target.value) || 0)}
                        className={styles.amountInput}
                      />
                    )}
                    {splitType === 'equal' && (
                      <span className={styles.calculatedAmount}>
                        {formatCurrency(getCalculatedShare('Me', parseFloat((document.querySelector('input[name="amount"]') as HTMLInputElement)?.value || '0')))}
                      </span>
                    )}
                  </div>

                  {/* Other participants */}
                  {participants.map((participant, index) => (
                    <div key={index} className={styles.participantRow}>
                      <div className={styles.participantInput}>
                        <input
                          type="text"
                          value={participant}
                          onChange={(e) => updateParticipant(index, e.target.value)}
                          placeholder="Enter name"
                        />
                        {participants.length > 1 && (
                          <button 
                            type="button" 
                            className={styles.removeParticipant}
                            onClick={() => removeParticipant(index)}
                          >
                            <X size={16} />
                          </button>
                        )}
                      </div>
                      {splitType === 'percentage' && participant.trim() && (
                        <input
                          type="number"
                          step="0.01"
                          min="0"
                          max="100"
                          placeholder="0"
                          value={percentages[participant] || ''}
                          onChange={(e) => updatePercentage(participant, parseFloat(e.target.value) || 0)}
                          className={styles.amountInput}
                        />
                      )}
                      {splitType === 'exact' && participant.trim() && (
                        <input
                          type="number"
                          step="0.01"
                          min="0"
                          placeholder="0.00"
                          value={exactAmounts[participant] || ''}
                          onChange={(e) => updateExactAmount(participant, parseFloat(e.target.value) || 0)}
                          className={styles.amountInput}
                        />
                      )}
                      {splitType === 'equal' && participant.trim() && (
                        <span className={styles.calculatedAmount}>
                          {formatCurrency(getCalculatedShare(participant, parseFloat((document.querySelector('input[name="amount"]') as HTMLInputElement)?.value || '0')))}
                        </span>
                      )}
                    </div>
                  ))}
                </div>
                <button 
                  type="button" 
                  className={styles.addParticipantButton}
                  onClick={addParticipant}
                >
                  <Plus size={16} />
                  Add Participant
                </button>
                
                {splitType === 'percentage' && (
                  <div className={styles.totalIndicator}>
                    Total: {Object.values(percentages).reduce((sum, val) => sum + val, 0).toFixed(1)}%
                    {Math.abs(Object.values(percentages).reduce((sum, val) => sum + val, 0) - 100) > 0.01 && (
                      <span className={styles.warning}> (must equal 100%)</span>
                    )}
                  </div>
                )}
                
                {splitType === 'exact' && (
                  <div className={styles.totalIndicator}>
                    Total: {formatCurrency(Object.values(exactAmounts).reduce((sum, val) => sum + val, 0))}
                    {Math.abs(Object.values(exactAmounts).reduce((sum, val) => sum + val, 0) - parseFloat((document.querySelector('input[name="amount"]') as HTMLInputElement)?.value || '0')) > 0.01 && (
                      <span className={styles.warning}> (must match total amount)</span>
                    )}
                  </div>
                )}
              </div>

              <div className={styles.formActions}>
                <button 
                  type="button" 
                  className={styles.cancelButton}
                  onClick={() => setShowAddModal(false)}
                >
                  Cancel
                </button>
                <button 
                  type="submit" 
                  className={styles.submitButton}
                  disabled={createMutation.isPending}
                >
                  {createMutation.isPending ? 'Creating...' : 'Create Split'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
