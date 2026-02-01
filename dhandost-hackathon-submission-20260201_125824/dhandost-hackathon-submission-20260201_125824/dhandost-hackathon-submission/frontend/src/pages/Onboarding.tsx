/**
 * Onboarding Flow - First-time user setup
 * Guides users through initial financial profile setup
 * Includes bank statement upload for instant data import
 */

import { useState, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import api from '../services/api';
import {
  ArrowRight,
  ArrowLeft,
  CheckCircle2,
  Wallet,
  Target,
  PiggyBank,
  TrendingUp,
  Sparkles,
  Upload,
  FileText,
  AlertCircle,
  RefreshCw,
  FileSpreadsheet,
  Download
} from 'lucide-react';
import styles from './Onboarding.module.css';

interface OnboardingData {
  monthlyIncome: string;
  primaryGoal: string;
  savingsGoal: string;
  topCategories: string[];
}

interface ImportResult {
  success: boolean;
  transactions_found: number;
  transactions_saved: number;
  summary?: {
    total_income: number;
    total_expenses: number;
    date_range: { start: string; end: string };
  };
  error?: string;
}

const GOALS = [
  { id: 'save', label: 'Build savings', icon: PiggyBank, description: 'Build an emergency fund and save for the future' },
  { id: 'budget', label: 'Better budgeting', icon: Wallet, description: 'Track spending and stick to budgets' },
  { id: 'debt', label: 'Pay off debt', icon: Target, description: 'Reduce debt and become debt-free' },
  { id: 'invest', label: 'Start investing', icon: TrendingUp, description: 'Grow wealth through smart investments' },
];

const CATEGORIES = [
  'Housing', 'Groceries', 'Transportation', 'Dining', 'Entertainment',
  'Shopping', 'Healthcare', 'Utilities', 'Education', 'Subscriptions'
];

const SUPPORTED_BANKS = [
  'HDFC Bank', 'ICICI Bank', 'SBI', 'Axis Bank', 'Kotak Bank',
  'Yes Bank', 'IndusInd Bank', 'IDFC First', 'Other'
];

export function Onboarding() {
  const navigate = useNavigate();
  const { user, refreshSession } = useAuth();
  const [step, setStep] = useState(1);
  const [data, setData] = useState<OnboardingData>({
    monthlyIncome: '',
    primaryGoal: '',
    savingsGoal: '20',
    topCategories: [],
  });
  
  // Bank statement upload state
  const [uploadMode, setUploadMode] = useState<'skip' | 'upload' | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedBank, setSelectedBank] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [importResult, setImportResult] = useState<ImportResult | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const totalSteps = 5; // Added one step for bank statement

  const handleNext = useCallback(async () => {
    if (step < totalSteps) {
      setStep(step + 1);
    } else {
      // Save onboarding data
      try {
        // Save to backend
        await api.updateUserProfile({
          monthly_income: parseFloat(data.monthlyIncome) || 0,
          savings_goal_percentage: parseFloat(data.savingsGoal) || 20,
          primary_goal: data.primaryGoal,
          top_categories: data.topCategories,
          onboarding_completed: true
        });
        
        // Refresh auth session to get updated onboarding status
        await refreshSession();
        
        // Navigate to dashboard (onboarding status is now in DynamoDB)
        navigate('/dashboard');
      } catch (error) {
        console.error('Error saving profile:', error);
      }
    }
  }, [step, data, navigate, refreshSession]);

  const handleBack = () => {
    if (step > 1) setStep(step - 1);
  };

  const toggleCategory = (category: string) => {
    setData(prev => ({
      ...prev,
      topCategories: prev.topCategories.includes(category)
        ? prev.topCategories.filter(c => c !== category)
        : prev.topCategories.length < 5
          ? [...prev.topCategories, category]
          : prev.topCategories
    }));
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      // Validate file type
      const validTypes = ['text/csv', 'application/pdf', 'application/vnd.ms-excel'];
      const isCSV = file.name.toLowerCase().endsWith('.csv');
      const isPDF = file.name.toLowerCase().endsWith('.pdf');
      
      if (!validTypes.includes(file.type) && !isCSV && !isPDF) {
        setUploadError('Please upload a CSV or PDF file');
        return;
      }
      
      // Validate file size (max 10MB)
      if (file.size > 10 * 1024 * 1024) {
        setUploadError('File size must be less than 10MB');
        return;
      }
      
      setSelectedFile(file);
      setUploadError(null);
      setImportResult(null);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    
    setIsUploading(true);
    setUploadError(null);
    
    try {
      // Read file as base64
      const base64Content = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
          const result = reader.result as string;
          // Remove the data URL prefix (e.g., "data:text/csv;base64,")
          const base64 = result.split(',')[1];
          resolve(base64);
        };
        reader.onerror = reject;
        reader.readAsDataURL(selectedFile);
      });
      
      // Determine file type
      const fileType = selectedFile.name.toLowerCase().endsWith('.pdf') ? 'pdf' : 'csv';
      
      // Upload to backend
      const response = await api.uploadBankStatement({
        file_content: base64Content,
        file_type: fileType,
        bank_name: selectedBank || undefined
      });
      
      if (response.success && response.data) {
        setImportResult({
          success: true,
          transactions_found: response.data.transactions_found,
          transactions_saved: response.data.transactions_saved,
          summary: response.data.summary
        });
      } else {
        setUploadError(response.message || 'Failed to process bank statement');
      }
      
    } catch (error) {
      console.error('Upload error:', error);
      setUploadError(error instanceof Error ? error.message : 'Failed to upload file');
    } finally {
      setIsUploading(false);
    }
  };

  const canProceed = () => {
    switch (step) {
      case 1: return true; // Welcome step
      case 2: return data.monthlyIncome !== '';
      case 3: return data.primaryGoal !== '';
      case 4: return uploadMode !== null; // Bank statement step - must choose
      case 5: return data.topCategories.length >= 3;
      default: return false;
    }
  };

  return (
    <div className={styles.onboardingPage}>
      {/* Progress Bar */}
      <div className={styles.progressBar}>
        <div 
          className={styles.progressFill} 
          style={{ width: `${(step / totalSteps) * 100}%` }}
        />
      </div>

      <div className={styles.container}>
        {/* Step 1: Welcome */}
        {step === 1 && (
          <div className={styles.step}>
            <div className={styles.welcomeIcon}>
              <Sparkles size={48} />
            </div>
            <h1>Welcome to DhanDost, {user?.name?.split(' ')[0] || 'friend'}!</h1>
            <p className={styles.subtitle}>
              Let's set up your financial profile. This will only take a minute 
              and helps me give you personalized advice.
            </p>
            <div className={styles.welcomeFeatures}>
              <div className={styles.welcomeFeature}>
                <CheckCircle2 size={20} />
                <span>Personalized insights</span>
              </div>
              <div className={styles.welcomeFeature}>
                <CheckCircle2 size={20} />
                <span>Smart budget recommendations</span>
              </div>
              <div className={styles.welcomeFeature}>
                <CheckCircle2 size={20} />
                <span>Import your existing transactions</span>
              </div>
              <div className={styles.welcomeFeature}>
                <CheckCircle2 size={20} />
                <span>Your data stays private</span>
              </div>
            </div>
          </div>
        )}

        {/* Step 2: Income */}
        {step === 2 && (
          <div className={styles.step}>
            <div className={styles.stepHeader}>
              <Wallet size={32} className={styles.stepIcon} />
              <h2>What's your monthly income?</h2>
              <p>This helps me suggest realistic budgets for you.</p>
            </div>
            
            <div className={styles.incomeInput}>
              <span className={styles.currencySymbol}>₹</span>
              <input
                type="number"
                value={data.monthlyIncome}
                onChange={(e) => setData({ ...data, monthlyIncome: e.target.value })}
                placeholder="0"
                autoFocus
              />
              <span className={styles.perMonth}>/ month</span>
            </div>

            <div className={styles.quickAmounts}>
              {['30000', '50000', '75000', '100000'].map(amount => (
                <button
                  key={amount}
                  className={`${styles.quickAmount} ${data.monthlyIncome === amount ? styles.selected : ''}`}
                  onClick={() => setData({ ...data, monthlyIncome: amount })}
                >
                  ₹{parseInt(amount).toLocaleString('en-IN')}
                </button>
              ))}
            </div>

            <p className={styles.privacyNote}>
              🔒 Your financial data is encrypted and never shared
            </p>
          </div>
        )}

        {/* Step 3: Goals */}
        {step === 3 && (
          <div className={styles.step}>
            <div className={styles.stepHeader}>
              <Target size={32} className={styles.stepIcon} />
              <h2>What's your primary financial goal?</h2>
              <p>I'll tailor my advice to help you achieve it.</p>
            </div>

            <div className={styles.goalGrid}>
              {GOALS.map(goal => (
                <button
                  key={goal.id}
                  className={`${styles.goalCard} ${data.primaryGoal === goal.id ? styles.selected : ''}`}
                  onClick={() => setData({ ...data, primaryGoal: goal.id })}
                >
                  <goal.icon size={28} className={styles.goalIcon} />
                  <span className={styles.goalLabel}>{goal.label}</span>
                  <span className={styles.goalDescription}>{goal.description}</span>
                </button>
              ))}
            </div>

            {data.primaryGoal && (
              <div className={styles.savingsSlider}>
                <label>
                  Target savings rate: <strong>{data.savingsGoal}%</strong> of income
                </label>
                <input
                  type="range"
                  min="5"
                  max="50"
                  step="5"
                  value={data.savingsGoal}
                  onChange={(e) => setData({ ...data, savingsGoal: e.target.value })}
                />
                <div className={styles.sliderLabels}>
                  <span>5%</span>
                  <span>50%</span>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Step 4: Bank Statement Upload */}
        {step === 4 && (
          <div className={styles.step}>
            <div className={styles.stepHeader}>
              <FileText size={32} className={styles.stepIcon} />
              <h2>Import your transaction history</h2>
              <p>Upload a bank statement to start with your actual data!</p>
            </div>

            {!uploadMode && (
              <div className={styles.uploadChoice}>
                <button 
                  className={styles.uploadOption}
                  onClick={() => setUploadMode('upload')}
                >
                  <Upload size={32} />
                  <span className={styles.optionTitle}>Upload Bank Statement</span>
                  <span className={styles.optionDesc}>
                    Import your transactions automatically from a CSV or PDF statement
                  </span>
                </button>
                
                <button 
                  className={styles.skipOption}
                  onClick={() => setUploadMode('skip')}
                >
                  <ArrowRight size={24} />
                  <span>Skip for now</span>
                  <span className={styles.optionDesc}>
                    I'll enter transactions manually
                  </span>
                </button>
              </div>
            )}

            {uploadMode === 'upload' && !importResult && (
              <div className={styles.uploadArea}>
                {/* Bank Selection */}
                <div className={styles.bankSelect}>
                  <label>Select your bank (optional)</label>
                  <select 
                    value={selectedBank} 
                    onChange={(e) => setSelectedBank(e.target.value)}
                  >
                    <option value="">-- Select Bank --</option>
                    {SUPPORTED_BANKS.map(bank => (
                      <option key={bank} value={bank}>{bank}</option>
                    ))}
                  </select>
                </div>

                {/* File Upload */}
                <div 
                  className={`${styles.dropZone} ${selectedFile ? styles.hasFile : ''}`}
                  onClick={() => fileInputRef.current?.click()}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".csv,.pdf"
                    onChange={handleFileSelect}
                    style={{ display: 'none' }}
                  />
                  
                  {selectedFile ? (
                    <>
                      <FileSpreadsheet size={40} />
                      <span className={styles.fileName}>{selectedFile.name}</span>
                      <span className={styles.fileSize}>
                        {(selectedFile.size / 1024).toFixed(1)} KB
                      </span>
                    </>
                  ) : (
                    <>
                      <Download size={40} />
                      <span>Drop your bank statement here</span>
                      <span className={styles.fileFormats}>Supports CSV, PDF (max 10MB)</span>
                    </>
                  )}
                </div>

                {uploadError && (
                  <div className={styles.errorMessage}>
                    <AlertCircle size={18} />
                    <span>{uploadError}</span>
                  </div>
                )}

                <div className={styles.uploadActions}>
                  <button 
                    className={styles.backBtn}
                    onClick={() => setUploadMode(null)}
                  >
                    <ArrowLeft size={16} />
                    Back
                  </button>
                  
                  <button
                    className={styles.uploadBtn}
                    onClick={handleUpload}
                    disabled={!selectedFile || isUploading}
                  >
                    {isUploading ? (
                      <>
                        <RefreshCw size={18} className={styles.spinning} />
                        Analyzing...
                      </>
                    ) : (
                      <>
                        <Upload size={18} />
                        Upload & Import
                      </>
                    )}
                  </button>
                </div>

                <p className={styles.privacyNote}>
                  🔒 Your statement is processed securely and not stored permanently
                </p>
              </div>
            )}

            {importResult && (
              <div className={styles.importSuccess}>
                <CheckCircle2 size={48} className={styles.successIcon} />
                <h3>Import Successful!</h3>
                <p>
                  Found <strong>{importResult.transactions_found}</strong> transactions,{' '}
                  imported <strong>{importResult.transactions_saved}</strong> successfully.
                </p>
                
                {importResult.summary && (
                  <div className={styles.importSummary}>
                    <div className={styles.summaryItem}>
                      <span>Total Income</span>
                      <strong>₹{importResult.summary.total_income.toLocaleString('en-IN')}</strong>
                    </div>
                    <div className={styles.summaryItem}>
                      <span>Total Expenses</span>
                      <strong>₹{importResult.summary.total_expenses.toLocaleString('en-IN')}</strong>
                    </div>
                    {importResult.summary.date_range?.start && (
                      <div className={styles.summaryItem}>
                        <span>Date Range</span>
                        <strong>
                          {importResult.summary.date_range.start} to {importResult.summary.date_range.end}
                        </strong>
                      </div>
                    )}
                  </div>
                )}
                
                <p className={styles.nextStepHint}>
                  Great! Your transactions are ready. Let's finish setting up.
                </p>
              </div>
            )}

            {uploadMode === 'skip' && (
              <div className={styles.skipConfirm}>
                <FileText size={48} className={styles.skipIcon} />
                <h3>No problem!</h3>
                <p>
                  You can always import bank statements later from Settings, 
                  or add transactions manually using the app.
                </p>
              </div>
            )}
          </div>
        )}

        {/* Step 5: Categories */}
        {step === 5 && (
          <div className={styles.step}>
            <div className={styles.stepHeader}>
              <PiggyBank size={32} className={styles.stepIcon} />
              <h2>Where do you spend the most?</h2>
              <p>Select 3-5 categories to help me track your spending.</p>
            </div>

            <div className={styles.categoryGrid}>
              {CATEGORIES.map(category => (
                <button
                  key={category}
                  className={`${styles.categoryChip} ${data.topCategories.includes(category) ? styles.selected : ''}`}
                  onClick={() => toggleCategory(category)}
                  disabled={!data.topCategories.includes(category) && data.topCategories.length >= 5}
                >
                  {data.topCategories.includes(category) && <CheckCircle2 size={16} />}
                  {category}
                </button>
              ))}
            </div>

            <p className={styles.selectionCount}>
              {data.topCategories.length}/5 categories selected
              {data.topCategories.length < 3 && <span> (select at least 3)</span>}
            </p>
          </div>
        )}

        {/* Navigation */}
        <div className={styles.navigation}>
          {step > 1 && (
            <button className={styles.backButton} onClick={handleBack}>
              <ArrowLeft size={18} />
              Back
            </button>
          )}
          
          <button 
            className={styles.nextButton}
            onClick={handleNext}
            disabled={!canProceed()}
          >
            {step === totalSteps ? (
              <>
                Get Started
                <Sparkles size={18} />
              </>
            ) : (
              <>
                Continue
                <ArrowRight size={18} />
              </>
            )}
          </button>
        </div>

        {/* Step Indicator */}
        <div className={styles.stepIndicator}>
          {Array.from({ length: totalSteps }, (_, i) => (
            <div 
              key={i}
              className={`${styles.stepDot} ${i + 1 <= step ? styles.active : ''}`}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
