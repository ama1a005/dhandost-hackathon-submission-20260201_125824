/**
 * Authentication Pages - Sign In, Sign Up, Onboarding
 * Editorial Finance Aesthetic with warm, trustworthy design
 */

import { useState, useCallback } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { 
  Mail, 
  Lock, 
  User, 
  ArrowRight, 
  Eye, 
  EyeOff,
  CheckCircle2,
  AlertCircle,
  RefreshCw
} from 'lucide-react';
import styles from './Auth.module.css';

type AuthView = 'signin' | 'signup' | 'verify' | 'forgot' | 'reset';

export function Auth() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { signIn, signUp, confirmSignUp, resendCode, forgotPassword, confirmForgotPassword } = useAuth();
  
  const initialView = searchParams.get('view') as AuthView || 'signin';
  const [view, setView] = useState<AuthView>(initialView);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  
  // Form state
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [verificationCode, setVerificationCode] = useState('');
  const [pendingEmail, setPendingEmail] = useState('');

  const resetMessages = () => {
    setError(null);
    setSuccess(null);
  };

  const handleSignIn = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    resetMessages();
    setIsLoading(true);

    const result = await signIn(email, password);
    
    if (result.success) {
      navigate('/dashboard');
    } else if (result.needsConfirmation) {
      setPendingEmail(email);
      setView('verify');
    } else {
      setError(result.error || 'Failed to sign in');
    }
    
    setIsLoading(false);
  }, [email, password, signIn, navigate]);

  const handleSignUp = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    resetMessages();

    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    if (password.length < 8) {
      setError('Password must be at least 8 characters');
      return;
    }

    setIsLoading(true);

    const result = await signUp(email, password, name);
    
    if (result.success) {
      setPendingEmail(email);
      setView('verify');
      setSuccess('Account created! Please check your email for a verification code.');
    } else {
      setError(result.error || 'Failed to create account');
    }
    
    setIsLoading(false);
  }, [email, password, confirmPassword, name, signUp]);

  const handleVerify = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    resetMessages();
    setIsLoading(true);

    const result = await confirmSignUp(pendingEmail, verificationCode);
    
    if (result.success) {
      setSuccess('Email verified! Please sign in.');
      setView('signin');
      setEmail(pendingEmail);
    } else {
      setError(result.error || 'Failed to verify code');
    }
    
    setIsLoading(false);
  }, [pendingEmail, verificationCode, confirmSignUp]);

  const handleResendCode = useCallback(async () => {
    resetMessages();
    setIsLoading(true);

    const result = await resendCode(pendingEmail);
    
    if (result.success) {
      setSuccess('Verification code sent!');
    } else {
      setError(result.error || 'Failed to resend code');
    }
    
    setIsLoading(false);
  }, [pendingEmail, resendCode]);

  const handleForgotPassword = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    resetMessages();
    setIsLoading(true);

    const result = await forgotPassword(email);
    
    if (result.success) {
      setPendingEmail(email);
      setView('reset');
      setSuccess('Password reset code sent to your email.');
    } else {
      setError(result.error || 'Failed to send reset code');
    }
    
    setIsLoading(false);
  }, [email, forgotPassword]);

  const handleResetPassword = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    resetMessages();

    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    setIsLoading(true);

    const result = await confirmForgotPassword(pendingEmail, verificationCode, password);
    
    if (result.success) {
      setSuccess('Password reset successful! Please sign in.');
      setView('signin');
      setPassword('');
    } else {
      setError(result.error || 'Failed to reset password');
    }
    
    setIsLoading(false);
  }, [pendingEmail, verificationCode, password, confirmPassword, confirmForgotPassword]);

  return (
    <div className={styles.authPage}>
      {/* Left Panel - Branding */}
      <div className={styles.brandPanel}>
        <div className={styles.brandContent}>
          <div className={styles.logoWrapper}>
            <div className={styles.logo}>
              <img src="/logo.png" alt="DhanDost" style={{ width: '80px', height: '80px' }} />
            </div>
            <h1>DhanDost</h1>
          </div>
          
          <div className={styles.tagline}>
            <h2>Your intelligent financial companion</h2>
            <p>
              Take control of your finances with AI-powered insights, 
              smart budgeting, and personalized recommendations.
            </p>
          </div>

          <div className={styles.features}>
            <div className={styles.feature}>
              <CheckCircle2 size={20} />
              <span>Track expenses effortlessly</span>
            </div>
            <div className={styles.feature}>
              <CheckCircle2 size={20} />
              <span>Smart budget recommendations</span>
            </div>
            <div className={styles.feature}>
              <CheckCircle2 size={20} />
              <span>Cash flow forecasting</span>
            </div>
            <div className={styles.feature}>
              <CheckCircle2 size={20} />
              <span>Split bills with friends</span>
            </div>
          </div>
        </div>
        
        <div className={styles.brandFooter}>
          <p>Trusted by thousands of users worldwide</p>
        </div>
      </div>

      {/* Right Panel - Auth Forms */}
      <div className={styles.formPanel}>
        <div className={styles.formContainer}>
          {/* Sign In Form */}
          {view === 'signin' && (
            <form onSubmit={handleSignIn} className={styles.form}>
              <div className={styles.formHeader}>
                <h2>Welcome back</h2>
                <p>Sign in to continue to DhanDost</p>
              </div>

              {error && (
                <div className={styles.alert + ' ' + styles.alertError}>
                  <AlertCircle size={18} />
                  <span>{error}</span>
                </div>
              )}

              {success && (
                <div className={styles.alert + ' ' + styles.alertSuccess}>
                  <CheckCircle2 size={18} />
                  <span>{success}</span>
                </div>
              )}

              <div className={styles.inputGroup}>
                <label htmlFor="email">Email</label>
                <div className={styles.inputWrapper}>
                  <Mail size={18} className={styles.inputIcon} />
                  <input
                    id="email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    required
                    autoComplete="email"
                  />
                </div>
              </div>

              <div className={styles.inputGroup}>
                <div className={styles.labelRow}>
                  <label htmlFor="password">Password</label>
                  <button
                    type="button"
                    className={styles.linkButton}
                    onClick={() => { resetMessages(); setView('forgot'); }}
                  >
                    Forgot password?
                  </button>
                </div>
                <div className={styles.inputWrapper}>
                  <Lock size={18} className={styles.inputIcon} />
                  <input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    required
                    autoComplete="current-password"
                  />
                  <button
                    type="button"
                    className={styles.togglePassword}
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                className={styles.submitButton}
                disabled={isLoading}
              >
                {isLoading ? (
                  <RefreshCw size={20} className={styles.spinning} />
                ) : (
                  <>
                    Sign in
                    <ArrowRight size={18} />
                  </>
                )}
              </button>

              <p className={styles.switchText}>
                Don't have an account?{' '}
                <button
                  type="button"
                  className={styles.linkButton}
                  onClick={() => { resetMessages(); setView('signup'); }}
                >
                  Create one
                </button>
              </p>
            </form>
          )}

          {/* Sign Up Form */}
          {view === 'signup' && (
            <form onSubmit={handleSignUp} className={styles.form}>
              <div className={styles.formHeader}>
                <h2>Create your account</h2>
                <p>Start your financial journey today</p>
              </div>

              {error && (
                <div className={styles.alert + ' ' + styles.alertError}>
                  <AlertCircle size={18} />
                  <span>{error}</span>
                </div>
              )}

              <div className={styles.inputGroup}>
                <label htmlFor="name">Full name</label>
                <div className={styles.inputWrapper}>
                  <User size={18} className={styles.inputIcon} />
                  <input
                    id="name"
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="John Doe"
                    required
                    autoComplete="name"
                  />
                </div>
              </div>

              <div className={styles.inputGroup}>
                <label htmlFor="signup-email">Email</label>
                <div className={styles.inputWrapper}>
                  <Mail size={18} className={styles.inputIcon} />
                  <input
                    id="signup-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    required
                    autoComplete="email"
                  />
                </div>
              </div>

              <div className={styles.inputGroup}>
                <label htmlFor="signup-password">Password</label>
                <div className={styles.inputWrapper}>
                  <Lock size={18} className={styles.inputIcon} />
                  <input
                    id="signup-password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Create a password"
                    required
                    autoComplete="new-password"
                    minLength={8}
                  />
                  <button
                    type="button"
                    className={styles.togglePassword}
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
                <span className={styles.hint}>At least 8 characters with upper/lowercase and numbers</span>
              </div>

              <div className={styles.inputGroup}>
                <label htmlFor="confirm-password">Confirm password</label>
                <div className={styles.inputWrapper}>
                  <Lock size={18} className={styles.inputIcon} />
                  <input
                    id="confirm-password"
                    type={showPassword ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Confirm your password"
                    required
                    autoComplete="new-password"
                  />
                </div>
              </div>

              <button
                type="submit"
                className={styles.submitButton}
                disabled={isLoading}
              >
                {isLoading ? (
                  <RefreshCw size={20} className={styles.spinning} />
                ) : (
                  <>
                    Create account
                    <ArrowRight size={18} />
                  </>
                )}
              </button>

              <p className={styles.switchText}>
                Already have an account?{' '}
                <button
                  type="button"
                  className={styles.linkButton}
                  onClick={() => { resetMessages(); setView('signin'); }}
                >
                  Sign in
                </button>
              </p>
            </form>
          )}

          {/* Verification Form */}
          {view === 'verify' && (
            <form onSubmit={handleVerify} className={styles.form}>
              <div className={styles.formHeader}>
                <h2>Verify your email</h2>
                <p>We sent a code to <strong>{pendingEmail}</strong></p>
              </div>

              {error && (
                <div className={styles.alert + ' ' + styles.alertError}>
                  <AlertCircle size={18} />
                  <span>{error}</span>
                </div>
              )}

              {success && (
                <div className={styles.alert + ' ' + styles.alertSuccess}>
                  <CheckCircle2 size={18} />
                  <span>{success}</span>
                </div>
              )}

              <div className={styles.inputGroup}>
                <label htmlFor="code">Verification code</label>
                <div className={styles.inputWrapper}>
                  <input
                    id="code"
                    type="text"
                    value={verificationCode}
                    onChange={(e) => setVerificationCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    placeholder="Enter 6-digit code"
                    required
                    autoComplete="one-time-code"
                    className={styles.codeInput}
                    maxLength={6}
                  />
                </div>
              </div>

              <button
                type="submit"
                className={styles.submitButton}
                disabled={isLoading || verificationCode.length !== 6}
              >
                {isLoading ? (
                  <RefreshCw size={20} className={styles.spinning} />
                ) : (
                  <>
                    Verify email
                    <ArrowRight size={18} />
                  </>
                )}
              </button>

              <p className={styles.switchText}>
                Didn't receive a code?{' '}
                <button
                  type="button"
                  className={styles.linkButton}
                  onClick={handleResendCode}
                  disabled={isLoading}
                >
                  Resend code
                </button>
              </p>

              <button
                type="button"
                className={styles.backButton}
                onClick={() => { resetMessages(); setView('signin'); }}
              >
                Back to sign in
              </button>
            </form>
          )}

          {/* Forgot Password Form */}
          {view === 'forgot' && (
            <form onSubmit={handleForgotPassword} className={styles.form}>
              <div className={styles.formHeader}>
                <h2>Reset your password</h2>
                <p>Enter your email to receive a reset code</p>
              </div>

              {error && (
                <div className={styles.alert + ' ' + styles.alertError}>
                  <AlertCircle size={18} />
                  <span>{error}</span>
                </div>
              )}

              <div className={styles.inputGroup}>
                <label htmlFor="forgot-email">Email</label>
                <div className={styles.inputWrapper}>
                  <Mail size={18} className={styles.inputIcon} />
                  <input
                    id="forgot-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    required
                    autoComplete="email"
                  />
                </div>
              </div>

              <button
                type="submit"
                className={styles.submitButton}
                disabled={isLoading}
              >
                {isLoading ? (
                  <RefreshCw size={20} className={styles.spinning} />
                ) : (
                  <>
                    Send reset code
                    <ArrowRight size={18} />
                  </>
                )}
              </button>

              <button
                type="button"
                className={styles.backButton}
                onClick={() => { resetMessages(); setView('signin'); }}
              >
                Back to sign in
              </button>
            </form>
          )}

          {/* Reset Password Form */}
          {view === 'reset' && (
            <form onSubmit={handleResetPassword} className={styles.form}>
              <div className={styles.formHeader}>
                <h2>Create new password</h2>
                <p>Enter the code sent to <strong>{pendingEmail}</strong></p>
              </div>

              {error && (
                <div className={styles.alert + ' ' + styles.alertError}>
                  <AlertCircle size={18} />
                  <span>{error}</span>
                </div>
              )}

              {success && (
                <div className={styles.alert + ' ' + styles.alertSuccess}>
                  <CheckCircle2 size={18} />
                  <span>{success}</span>
                </div>
              )}

              <div className={styles.inputGroup}>
                <label htmlFor="reset-code">Reset code</label>
                <div className={styles.inputWrapper}>
                  <input
                    id="reset-code"
                    type="text"
                    value={verificationCode}
                    onChange={(e) => setVerificationCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    placeholder="Enter 6-digit code"
                    required
                    autoComplete="one-time-code"
                    className={styles.codeInput}
                    maxLength={6}
                  />
                </div>
              </div>

              <div className={styles.inputGroup}>
                <label htmlFor="new-password">New password</label>
                <div className={styles.inputWrapper}>
                  <Lock size={18} className={styles.inputIcon} />
                  <input
                    id="new-password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Create new password"
                    required
                    autoComplete="new-password"
                    minLength={8}
                  />
                  <button
                    type="button"
                    className={styles.togglePassword}
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </div>

              <div className={styles.inputGroup}>
                <label htmlFor="confirm-new-password">Confirm password</label>
                <div className={styles.inputWrapper}>
                  <Lock size={18} className={styles.inputIcon} />
                  <input
                    id="confirm-new-password"
                    type={showPassword ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Confirm new password"
                    required
                    autoComplete="new-password"
                  />
                </div>
              </div>

              <button
                type="submit"
                className={styles.submitButton}
                disabled={isLoading}
              >
                {isLoading ? (
                  <RefreshCw size={20} className={styles.spinning} />
                ) : (
                  <>
                    Reset password
                    <ArrowRight size={18} />
                  </>
                )}
              </button>

              <button
                type="button"
                className={styles.backButton}
                onClick={() => { resetMessages(); setView('signin'); }}
              >
                Back to sign in
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
