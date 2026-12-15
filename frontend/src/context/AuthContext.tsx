import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import {
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signInWithPhoneNumber,
  signInWithPopup,
  signOut as firebaseSignOut,
  type ConfirmationResult,
  type User,
} from 'firebase/auth';
import { auth, createRecaptchaVerifier, googleProvider } from '../lib/firebase';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  error: string | null;
  signInWithGoogle: () => Promise<User>;
  signInWithEmail: (email: string, password: string) => Promise<User>;
  sendPhoneOtp: (phoneNumber: string, containerId?: string) => Promise<void>;
  verifyPhoneOtp: (code: string) => Promise<User>;
  signOut: () => Promise<void>;
  clearError: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Authentication failed. Please try again.';
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirmationResult, setConfirmationResult] = useState<ConfirmationResult | null>(null);

  useEffect(() => {
    let active = true;
    const unsubscribe = onAuthStateChanged(
      auth,
      (nextUser) => {
        if (!active) return;
        setUser(nextUser);
        setLoading(false);
      },
      (authError) => {
        if (!active) return;
        setError(errorMessage(authError));
        setLoading(false);
      },
    );

    return () => {
      active = false;
      unsubscribe();
    };
  }, []);

  const value = useMemo<AuthContextValue>(() => ({
    user,
    loading,
    error,
    clearError: () => setError(null),
    signInWithGoogle: async () => {
      try {
        setError(null);
        return (await signInWithPopup(auth, googleProvider)).user;
      } catch (authError) {
        const message = errorMessage(authError);
        setError(message);
        throw new Error(message);
      }
    },
    signInWithEmail: async (email, password) => {
      try {
        setError(null);
        return (await signInWithEmailAndPassword(auth, email, password)).user;
      } catch (authError) {
        const message = errorMessage(authError);
        setError(message);
        throw new Error(message);
      }
    },
    sendPhoneOtp: async (phoneNumber, containerId = 'recaptcha-container') => {
      try {
        setError(null);
        const verifier = createRecaptchaVerifier(containerId);
        setConfirmationResult(await signInWithPhoneNumber(auth, phoneNumber, verifier));
      } catch (authError) {
        const message = errorMessage(authError);
        setError(message);
        throw new Error(message);
      }
    },
    verifyPhoneOtp: async (code) => {
      if (!confirmationResult) {
        const message = 'Request a phone verification code first.';
        setError(message);
        throw new Error(message);
      }
      try {
        setError(null);
        const result = await confirmationResult.confirm(code);
        setConfirmationResult(null);
        return result.user;
      } catch (authError) {
        const message = errorMessage(authError);
        setError(message);
        throw new Error(message);
      }
    },
    signOut: async () => {
      try {
        setError(null);
        await firebaseSignOut(auth);
        setConfirmationResult(null);
      } catch (authError) {
        const message = errorMessage(authError);
        setError(message);
        throw new Error(message);
      }
    },
  }), [confirmationResult, error, loading, user]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside an AuthProvider.');
  return context;
}
