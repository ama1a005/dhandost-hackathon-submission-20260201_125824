import { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import api from '../services/api';
import {
    User as UserIcon,
    Wallet,
    Save,
    Bell,
    Shield,
    Loader2,
    CheckCircle2,
    AlertCircle,
    Link as LinkIcon,
    ExternalLink,
    CheckCircle,
    XCircle
} from 'lucide-react';
import styles from './Settings.module.css';

export function Settings() {
    const { user } = useAuth();
    const [isLoading, setIsLoading] = useState(true);
    const [isSaving, setIsSaving] = useState(false);
    const [message, setMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null);
    
    // Fi Money integration state
    const [fiMoneyStatus, setFiMoneyStatus] = useState<{
        authenticated: boolean;
        expiresAt?: number;
        isChecking: boolean;
    }>({ authenticated: false, isChecking: true });

    const [formData, setFormData] = useState({
        name: '',
        email: '',
        monthly_income: 0,
        savings_goal_percentage: 20,
        currency: 'INR',
        notifications: {
            email: true,
            push: true,
            budget_alerts: true,
            weekly_summary: true
        }
    });

    useEffect(() => {
        const fetchProfile = async () => {
            try {
                const response = await api.getUserProfile();
                if (response.success && response.data) {
                    const profile = response.data;
                    setFormData({
                        name: profile.name || user?.name || '',
                        email: profile.email || user?.email || '',
                        monthly_income: profile.profile?.monthly_income || profile.monthly_income || 0,
                        savings_goal_percentage: profile.profile?.savings_goal_percentage || profile.savings_goal_percentage || 20,
                        currency: profile.settings?.currency || 'INR',
                        notifications: profile.settings?.notification_preferences || {
                            email: true,
                            push: true,
                            budget_alerts: true,
                            weekly_summary: true
                        }
                    });
                }
            } catch (error) {
                console.error('Error fetching profile:', error);
            } finally {
                setIsLoading(false);
            }
        };

        fetchProfile();
        checkFiMoneyStatus();
    }, [user]);

    const checkFiMoneyStatus = async () => {
        if (!user?.id) return;
        
        try {
            const response = await api.getFiMoneyStatus(user.id);
            setFiMoneyStatus({
                authenticated: response.data?.authenticated || false,
                expiresAt: response.data?.expiresAt,
                isChecking: false
            });
        } catch (error) {
            console.error('Error checking Fi Money status:', error);
            setFiMoneyStatus({ authenticated: false, isChecking: false });
        }
    };

    const handleConnectFiMoney = async () => {
        try {
            setMessage({ type: 'success', text: 'Connecting to Fi Money...' });
            
            // Step 1: Call the login-url endpoint to get the Fi Money login URL
            const response = await fetch('https://rmlq7kvpb3.execute-api.us-east-1.amazonaws.com/prod/login-url');
            
            if (!response.ok) {
                throw new Error('Failed to get Fi Money login URL');
            }
            
            const data = await response.json();
            
            // Step 2: Extract the login_url from the response
            if (data.status === 'login_required' && data.login_url) {
                const loginUrl = data.login_url;
                
                // Step 3: Open the login URL in a new window
                const authWindow = window.open(
                    loginUrl,
                    'Fi Money Authentication',
                    'width=500,height=700,left=100,top=100'
                );
                
                if (!authWindow) {
                    setMessage({ type: 'error', text: 'Please allow pop-ups to connect Fi Money.' });
                    return;
                }
                
                setMessage({ type: 'success', text: 'Fi Money authentication window opened. Please complete the login.' });
                
                // Poll for window close and automatically send login_url to confirmation endpoint
                const pollTimer = setInterval(() => {
                    if (authWindow?.closed) {
                        clearInterval(pollTimer);
                        // Automatically send the login_url to the confirmation endpoint
                        confirmFiMoneyAuth(loginUrl);
                    }
                }, 500);
            } else {
                setMessage({ type: 'error', text: 'Invalid response from Fi Money service.' });
            }
        } catch (error) {
            console.error('Error connecting to Fi Money:', error);
            setMessage({ type: 'error', text: 'Failed to connect to Fi Money. Please try again.' });
        }
    };

    const confirmFiMoneyAuth = async (loginUrl: string) => {
        if (!user?.id) return;
        
        try {
            setMessage({ type: 'success', text: 'Confirming Fi Money authentication...' });
            
            // Use the API service to send the confirmation with proper auth headers
            const response = await api.confirmFiMoneyAuth(
                user.id,
                crypto.randomUUID(),
                loginUrl
            );
            
            console.log('Fi Money confirmation result:', response);
            
            if (response.success && response.data) {
                setMessage({ type: 'success', text: 'Fi Money connected successfully!' });
                setFiMoneyStatus({
                    authenticated: true,
                    expiresAt: response.data.expiresAt,
                    isChecking: false
                });
                // Refresh the status after a short delay
                setTimeout(() => checkFiMoneyStatus(), 1000);
            } else {
                const errorMsg = response.message || 'Failed to connect Fi Money. Please try again.';
                console.error('Fi Money confirmation unsuccessful:', response);
                setMessage({ type: 'error', text: errorMsg });
            }
        } catch (error) {
            console.error('Error confirming Fi Money auth:', error);
            const errorMsg = error instanceof Error ? error.message : 'Failed to connect Fi Money. Please try again.';
            setMessage({ type: 'error', text: errorMsg });
        }
    };

    const handleSave = async (e: React.FormEvent) => {
        e.preventDefault();
        setIsSaving(true);
        setMessage(null);

        try {
            const response = await api.updateUserProfile({
                monthly_income: formData.monthly_income,
                savings_goal_percentage: formData.savings_goal_percentage,
                currency: formData.currency,
                notification_preferences: formData.notifications
            });

            if (response.success) {
                setMessage({ type: 'success', text: 'Settings updated successfully!' });
            } else {
                setMessage({ type: 'error', text: response.message || 'Failed to update settings.' });
            }
        } catch (error) {
            setMessage({ type: 'error', text: 'An unexpected error occurred.' });
        } finally {
            setIsSaving(false);
        }
    };

    const userInitials = formData.name
        ? formData.name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)
        : formData.email?.[0]?.toUpperCase() || 'U';

    if (isLoading) {
        return (
            <div className={styles.loadingContainer}>
                <Loader2 className={styles.spinning} size={40} />
                <p>Loading settings...</p>
            </div>
        );
    }

    return (
        <div className={styles.settingsPage}>
            <header className={styles.header}>
                <h1>Account Settings</h1>
                <p>Manage your profile, financial goals, and preferences.</p>
            </header>

            {message && (
                <div className={`${styles.alert} ${styles[message.type]}`}>
                    {message.type === 'success' ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
                    <span>{message.text}</span>
                </div>
            )}

            <form onSubmit={handleSave}>
                {/* Profile Section */}
                <section className={styles.section}>
                    <div className={styles.sectionHeader}>
                        <UserIcon className={styles.sectionIcon} size={24} />
                        <h2>Profile Information</h2>
                    </div>

                    <div className={styles.userInfo}>
                        <div className={styles.avatar}>{userInitials}</div>
                        <div className={styles.userDetails}>
                            <h3>{formData.name}</h3>
                            <p>{formData.email}</p>
                            <span className={styles.badge}>DhanDost Member</span>
                        </div>
                    </div>
                </section>

                {/* Financial Section */}
                <section className={styles.section}>
                    <div className={styles.sectionHeader}>
                        <Wallet className={styles.sectionIcon} size={24} />
                        <h2>Financial Configuration</h2>
                    </div>

                    <div className={styles.formGrid}>
                        <div className={styles.formGroup}>
                            <label>Monthly Income</label>
                            <div className={styles.inputWrapper}>
                                <span className={styles.currencyPrefix}>₹</span>
                                <input
                                    type="number"
                                    className={styles.input}
                                    value={formData.monthly_income}
                                    onChange={(e) => setFormData({ ...formData, monthly_income: parseFloat(e.target.value) })}
                                />
                            </div>
                        </div>

                        <div className={styles.formGroup}>
                            <label>Default Currency</label>
                            <select
                                className={styles.select}
                                value={formData.currency}
                                onChange={(e) => setFormData({ ...formData, currency: e.target.value })}
                            >
                                <option value="INR">Indian Rupee (₹)</option>
                                <option value="USD">US Dollar ($)</option>
                                <option value="EUR">Euro (€)</option>
                                <option value="GBP">British Pound (£)</option>
                            </select>
                        </div>
                    </div>

                    <div className={styles.formGroup}>
                        <label>Savings Goal: <strong>{formData.savings_goal_percentage}%</strong> of income</label>
                        <input
                            type="range"
                            className={styles.rangeInput}
                            min="0"
                            max="50"
                            step="5"
                            value={formData.savings_goal_percentage}
                            onChange={(e) => setFormData({ ...formData, savings_goal_percentage: parseInt(e.target.value) })}
                        />
                        <div className={styles.rangeLabels}>
                            <span>Aggressive Saving (0%)</span>
                            <span>Wealth Building (50%)</span>
                        </div>
                    </div>
                </section>

                {/* Notifications Section */}
                <section className={styles.section}>
                    <div className={styles.sectionHeader}>
                        <Bell className={styles.sectionIcon} size={24} />
                        <h2>Notifications</h2>
                    </div>

                    <div className={styles.toggleList}>
                        <div className={styles.toggleItem}>
                            <div className={styles.toggleText}>
                                <label>Email Notifications</label>
                                <p>Receive monthly summaries and security alerts via email.</p>
                            </div>
                            <input
                                type="checkbox"
                                checked={formData.notifications.email}
                                onChange={(e) => setFormData({
                                    ...formData,
                                    notifications: { ...formData.notifications, email: e.target.checked }
                                })}
                            />
                        </div>

                        <div className={styles.toggleItem}>
                            <div className={styles.toggleText}>
                                <label>Budget Alerts</label>
                                <p>Get notified when you reach 80% and 100% of your budget limits.</p>
                            </div>
                            <input
                                type="checkbox"
                                checked={formData.notifications.budget_alerts}
                                onChange={(e) => setFormData({
                                    ...formData,
                                    notifications: { ...formData.notifications, budget_alerts: e.target.checked }
                                })}
                            />
                        </div>
                    </div>
                </section>

                {/* Fi Money Integration Section */}
                <section className={styles.section}>
                    <div className={styles.sectionHeader}>
                        <LinkIcon className={styles.sectionIcon} size={24} />
                        <h2>Fi Money Integration</h2>
                    </div>

                    <div className={styles.integrationCard}>
                        <div className={styles.integrationHeader}>
                            <div className={styles.integrationLogo}>
                                <Wallet size={32} />
                            </div>
                            <div className={styles.integrationInfo}>
                                <h3>Fi Money</h3>
                                <p>Connect your Fi Money account to access real-time net worth, transactions, and portfolio data.</p>
                            </div>
                        </div>

                        <div className={styles.integrationStatus}>
                            {fiMoneyStatus.isChecking ? (
                                <div className={styles.statusBadge}>
                                    <Loader2 className={styles.spinning} size={16} />
                                    <span>Checking status...</span>
                                </div>
                            ) : fiMoneyStatus.authenticated ? (
                                <div className={`${styles.statusBadge} ${styles.connected}`}>
                                    <CheckCircle size={16} />
                                    <span>Connected</span>
                                    {fiMoneyStatus.expiresAt && (
                                        <span className={styles.expiryText}>
                                            • Expires {new Date(fiMoneyStatus.expiresAt).toLocaleTimeString()}
                                        </span>
                                    )}
                                </div>
                            ) : (
                                <div className={`${styles.statusBadge} ${styles.disconnected}`}>
                                    <XCircle size={16} />
                                    <span>Not Connected</span>
                                </div>
                            )}
                        </div>

                        <div className={styles.integrationActions}>
                            {fiMoneyStatus.authenticated ? (
                                <button
                                    type="button"
                                    className={styles.reconnectButton}
                                    onClick={handleConnectFiMoney}
                                >
                                    <ExternalLink size={18} />
                                    Reconnect Fi Money
                                </button>
                            ) : (
                                <button
                                    type="button"
                                    className={styles.connectButton}
                                    onClick={handleConnectFiMoney}
                                >
                                    <ExternalLink size={18} />
                                    Connect Fi Money
                                </button>
                            )}
                        </div>

                        <div className={styles.integrationHelp}>
                            <h4>How to connect:</h4>
                            <ol>
                                <li>Click "Connect Fi Money" button</li>
                                <li>Enter your Fi-registered phone number</li>
                                <li>Open Fi Money app → Net Worth → Talk to AI → Get Passcode</li>
                                <li>Enter the 6-digit passcode (not SMS OTP!)</li>
                                <li>Close the popup window after completing authentication</li>
                            </ol>
                        </div>
                    </div>
                </section>

                <section className={styles.section}>
                    <div className={styles.sectionHeader}>
                        <Shield className={styles.sectionIcon} size={24} />
                        <h2>Security & Privacy</h2>
                    </div>
                    <p className={styles.privacyText}>
                        Your data is stored securely in encrypted DynamoDB tables. DhanDost does not store your bank credentials.
                        Statements are processed in memory and never persisted in raw form.
                    </p>
                </section>

                <div className={styles.formActions}>
                    <button
                        type="submit"
                        className={styles.saveButton}
                        disabled={isSaving}
                    >
                        {isSaving ? (
                            <>
                                <Loader2 className={styles.spinning} size={18} />
                                Saving...
                            </>
                        ) : (
                            <>
                                <Save size={18} />
                                Save Changes
                            </>
                        )}
                    </button>
                </div>
            </form>
        </div>
    );
}
