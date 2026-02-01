/**
 * Authentication Context for DhanDost
 * Provides user authentication state and methods throughout the app
 */

import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from 'react';
import { Amplify } from 'aws-amplify';
import {
  signIn as amplifySignIn,
  signUp as amplifySignUp,
  signOut as amplifySignOut,
  confirmSignUp as amplifyConfirmSignUp,
  getCurrentUser,
  fetchAuthSession,
  resendSignUpCode,
  resetPassword,
  confirmResetPassword,
  type SignInInput,
  type SignUpInput,
} from 'aws-amplify/auth';

// Configure Amplify
Amplify.configure({
  Auth: {
    Cognito: {
      userPoolId: import.meta.env.VITE_COGNITO_USER_POOL_ID,
      userPoolClientId: import.meta.env.VITE_COGNITO_CLIENT_ID,
      signUpVerificationMethod: 'code',
    },
  },
});

export interface User {
  id: string;
  email: string;
  name?: string;
  emailVerified: boolean;
  onboardingCompleted?: boolean;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  accessToken: string | null;
  idToken: string | null;
}

export interface AuthContextType extends AuthState {
  signIn: (email: string, password: string) => Promise<{ success: boolean; needsConfirmation?: boolean; error?: string }>;
  signUp: (email: string, password: string, name: string) => Promise<{ success: boolean; error?: string }>;
  confirmSignUp: (email: string, code: string) => Promise<{ success: boolean; error?: string }>;
  signOut: () => Promise<void>;
  resendCode: (email: string) => Promise<{ success: boolean; error?: string }>;
  forgotPassword: (email: string) => Promise<{ success: boolean; error?: string }>;
  confirmForgotPassword: (email: string, code: string, newPassword: string) => Promise<{ success: boolean; error?: string }>;
  refreshSession: () => Promise<void>;
  getAuthHeader: () => Promise<Record<string, string>>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [state, setState] = useState<AuthState>({
    user: null,
    isAuthenticated: false,
    isLoading: true,
    accessToken: null,
    idToken: null,
  });

  // Check for existing session on mount
  useEffect(() => {
    checkAuthState();
  }, []);

  const checkAuthState = async () => {
    try {
      const currentUser = await getCurrentUser();
      const session = await fetchAuthSession();

      const accessToken = session.tokens?.accessToken?.toString() || null;
      const idToken = session.tokens?.idToken?.toString() || null;

      console.log('🔍 Auth State Check:', {
        hasCurrentUser: !!currentUser,
        hasAccessToken: !!accessToken,
        hasIdToken: !!idToken,
        accessTokenLength: accessToken?.length,
        idTokenLength: idToken?.length,
        userId: currentUser?.userId
      });

      // Extract user info from ID token payload
      const payload = session.tokens?.idToken?.payload;

      // Fetch user profile from API to get onboarding status
      let onboardingCompleted = false;
      try {
        const response = await fetch(`${import.meta.env.VITE_API_URL}/users/profile`, {
          headers: {
            'Authorization': `Bearer ${idToken}`,
            'Content-Type': 'application/json'
          }
        });
        
        if (response.ok) {
          const profileData = await response.json();
          onboardingCompleted = profileData?.data?.onboarding_completed || false;
          console.log('✅ Fetched onboarding status from API:', onboardingCompleted);
        }
      } catch (error) {
        console.warn('⚠️ Failed to fetch user profile, using default:', error);
      }

      const user: User = {
        id: currentUser.userId,
        email: payload?.email as string || currentUser.signInDetails?.loginId || '',
        name: payload?.name as string || payload?.['preferred_username'] as string || undefined,
        emailVerified: payload?.email_verified as boolean || false,
        onboardingCompleted,
      };

      setState({
        user,
        isAuthenticated: true,
        isLoading: false,
        accessToken,
        idToken,
      });
    } catch {
      setState({
        user: null,
        isAuthenticated: false,
        isLoading: false,
        accessToken: null,
        idToken: null,
      });
    }
  };

  const signIn = useCallback(async (email: string, password: string) => {
    try {
      const result = await amplifySignIn({
        username: email,
        password,
      } as SignInInput);

      if (result.isSignedIn) {
        await checkAuthState();
        return { success: true };
      }

      if (result.nextStep?.signInStep === 'CONFIRM_SIGN_UP') {
        return { success: false, needsConfirmation: true };
      }

      return { success: false, error: 'Sign in incomplete' };
    } catch (error: unknown) {
      const err = error as Error;
      console.error('Sign in error:', err);

      if (err.name === 'UserNotConfirmedException') {
        return { success: false, needsConfirmation: true };
      }

      return { success: false, error: err.message || 'Failed to sign in' };
    }
  }, []);

  const signUp = useCallback(async (email: string, password: string, name: string) => {
    try {
      await amplifySignUp({
        username: email,
        password,
        options: {
          userAttributes: {
            email,
            name,
          },
        },
      } as SignUpInput);

      return { success: true };
    } catch (error: unknown) {
      const err = error as Error;
      console.error('Sign up error:', err);
      return { success: false, error: err.message || 'Failed to create account' };
    }
  }, []);

  const confirmSignUp = useCallback(async (email: string, code: string) => {
    try {
      await amplifyConfirmSignUp({
        username: email,
        confirmationCode: code,
      });
      return { success: true };
    } catch (error: unknown) {
      const err = error as Error;
      console.error('Confirm sign up error:', err);
      return { success: false, error: err.message || 'Failed to verify code' };
    }
  }, []);

  const signOut = useCallback(async () => {
    try {
      await amplifySignOut();
      setState({
        user: null,
        isAuthenticated: false,
        isLoading: false,
        accessToken: null,
        idToken: null,
      });
    } catch (error) {
      console.error('Sign out error:', error);
    }
  }, []);

  const resendCode = useCallback(async (email: string) => {
    try {
      await resendSignUpCode({ username: email });
      return { success: true };
    } catch (error: unknown) {
      const err = error as Error;
      return { success: false, error: err.message || 'Failed to resend code' };
    }
  }, []);

  const forgotPassword = useCallback(async (email: string) => {
    try {
      await resetPassword({ username: email });
      return { success: true };
    } catch (error: unknown) {
      const err = error as Error;
      return { success: false, error: err.message || 'Failed to initiate password reset' };
    }
  }, []);

  const confirmForgotPassword = useCallback(async (email: string, code: string, newPassword: string) => {
    try {
      await confirmResetPassword({
        username: email,
        confirmationCode: code,
        newPassword,
      });
      return { success: true };
    } catch (error: unknown) {
      const err = error as Error;
      return { success: false, error: err.message || 'Failed to reset password' };
    }
  }, []);

  const refreshSession = useCallback(async () => {
    await checkAuthState();
  }, []);

  const getAuthHeader = useCallback(async (): Promise<Record<string, string>> => {
    try {
      const session = await fetchAuthSession();
      const accessToken = session.tokens?.accessToken?.toString();
      const idToken = session.tokens?.idToken?.toString();

      // IMPORTANT: Use ACCESS token for API Gateway Cognito authorizer
      // API Gateway validates the access token, not the ID token
      if (idToken) {
        return {
          'Authorization': `Bearer ${idToken}`, // Use ID Token for best compatibility
          'X-Access-Token': accessToken || '',  // Needed by Chat service for MCB Gateway
          'X-Id-Token': idToken || '',
          'X-User-Id': state.user?.id || '',
        };
      }
    } catch (error) {
      console.error('Error getting auth header:', error);
    }
    return {};
  }, [state.user]);

  const value: AuthContextType = {
    ...state,
    signIn,
    signUp,
    confirmSignUp,
    signOut,
    resendCode,
    forgotPassword,
    confirmForgotPassword,
    refreshSession,
    getAuthHeader,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}
