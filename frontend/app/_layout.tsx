import { StatusBar } from 'expo-status-bar';
import { Slot } from 'expo-router';
import { createContext, useContext, useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { SafeAreaView, SafeAreaProvider } from 'react-native-safe-area-context';

import { ApiError } from '../src/lib/api';
import { getProfile, Profile, ProfileResult } from '../src/lib/profile';
import { supabase } from '../src/lib/supabase';
import { SimulationBanner } from '../src/components/SimulationBanner';

type AuthMode = 'login' | 'signup';
type AuthState = 'loading' | 'signedOut' | 'signedIn';
export type ProfileState = (ProfileResult & { loading: boolean }) | null;

type AppContextValue = {
  authState: AuthState;
  profileError: string | null;
  profileState: ProfileState;
  retryProfile: () => Promise<void>;
  signOut: () => Promise<void>;
};

export const AppContext = createContext<AppContextValue | null>(null);

export function useAppContext(): AppContextValue {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useAppContext must be used inside the app layout');
  }
  return context;
}

const PROFILE_AUTH_RETRY_LIMIT = 3;
const PROFILE_AUTH_RETRY_DELAY_MS = 1000;

function wait(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

export default function RootLayout() {
  return (
    <SafeAreaProvider>
      <AppContent />
    </SafeAreaProvider>
  );
}

function AppContent() {
  const [authState, setAuthState] = useState<AuthState>('loading');
  const [profileState, setProfileState] = useState<ProfileState>(null);
  const [profileError, setProfileError] = useState<string | null>(null);
  const sessionRestored = useRef(false);

  const loadProfile = async (session?: { access_token?: string } | null) => {
    if (!session?.access_token) {
      setProfileState(null);
      setProfileError(null);
      return;
    }

    setProfileState((current) => ({
      profile: current?.profile ?? null,
      profileNotReady: false,
      loading: true,
    }));
    setProfileError(null);
    try {
      let result: ProfileResult;
      try {
        result = await getProfile();
      } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 401) {
          throw error;
        }

        for (let attempt = 0; attempt < PROFILE_AUTH_RETRY_LIMIT; attempt += 1) {
          await wait(PROFILE_AUTH_RETRY_DELAY_MS);
          const {
            data: { session: refreshedSession },
          } = await supabase.auth.getSession();
          if (!refreshedSession?.access_token) {
            continue;
          }

          try {
            result = await getProfile();
            setProfileState({ ...result, loading: false });
            return;
          } catch (retryError) {
            if (!(retryError instanceof ApiError) || retryError.status !== 401) {
              throw retryError;
            }
          }
        }

        setProfileState((current) => ({
          profile: current?.profile ?? null,
          profileNotReady: false,
          loading: true,
        }));
        return;
      }

      setProfileState({ ...result, loading: false });
    } catch (error) {
      setProfileState({
        profile: null,
        profileNotReady: false,
        loading: false,
      });
      setProfileError(
        error instanceof ApiError ? error.detail : 'Unable to load your profile.',
      );
    }
  };

  useEffect(() => {
    let mounted = true;
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (!mounted) return;
      sessionRestored.current = true;
      setAuthState(session ? 'signedIn' : 'signedOut');
      if (session?.access_token) {
        void loadProfile(session);
      }
    });

    const { data } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!mounted || !sessionRestored.current) return;
      setAuthState(session ? 'signedIn' : 'signedOut');
      if (session?.access_token) {
        void loadProfile(session);
      } else {
        setProfileState(null);
        setProfileError(null);
      }
    });

    return () => {
      mounted = false;
      data.subscription.unsubscribe();
    };
  }, []);

  const signOut = async () => {
    await supabase.auth.signOut();
  };

  const retryProfile = async () => {
    if (authState !== 'signedIn') return;
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (session?.access_token) {
      await loadProfile(session);
    }
  };

  const contextValue = { authState, profileError, profileState, retryProfile, signOut };

  return (
    <AppContext.Provider value={contextValue}>
      {authState === 'loading' ? (
        <LoadingScreen />
      ) : authState === 'signedOut' ? (
        <AuthScreen />
      ) : (
        <Slot />
      )}
    </AppContext.Provider>
  );
}

function AuthScreen() {
  const [mode, setMode] = useState<AuthMode>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setMessage(null);
    const result =
      mode === 'login'
        ? await supabase.auth.signInWithPassword({ email, password })
        : await supabase.auth.signUp({ email, password });
    setBusy(false);
    if (result.error) {
      setMessage(result.error.message);
    } else if (mode === 'signup' && !result.data.session) {
      setMessage('Account created. Check your email to confirm your account.');
    }
  };

  return (
    <Screen>
      <Text style={styles.title}>ChargeShare AI</Text>
      <Text style={styles.subtitle}>{mode === 'login' ? 'Welcome back' : 'Create your account'}</Text>
      <TextInput autoCapitalize="none" keyboardType="email-address" onChangeText={setEmail} placeholder="Email" style={styles.input} value={email} />
      <TextInput onChangeText={setPassword} placeholder="Password" secureTextEntry style={styles.input} value={password} />
      {message && <Text style={styles.error}>{message}</Text>}
      <PrimaryButton disabled={busy} label={busy ? 'Please wait...' : mode === 'login' ? 'Log in' : 'Sign up'} onPress={submit} />
      <Pressable onPress={() => setMode(mode === 'login' ? 'signup' : 'login')}>
        <Text style={styles.link}>{mode === 'login' ? 'Need an account? Sign up' : 'Already have an account? Log in'}</Text>
      </Pressable>
    </Screen>
  );
}

export function MessageScreen({
  message,
  actionLabel,
  onAction,
  onSignOut,
  title = 'Unable to continue',
}: {
  message: string;
  actionLabel: string;
  onAction: () => void;
  onSignOut: () => Promise<void>;
  title?: string;
}) {
  return (
    <Screen>
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.subtitle}>{message}</Text>
      <PrimaryButton label={actionLabel} onPress={onAction} />
      <SecondaryButton label="Sign out" onPress={() => void onSignOut()} />
    </Screen>
  );
}

export function LoadingScreen({ label = 'Loading...' }: { label?: string }) {
  return (
    <Screen>
      <ActivityIndicator size="large" color="#1261a0" />
      <Text style={styles.subtitle}>{label}</Text>
    </Screen>
  );
}

export function HomeScreen({
  role,
  profile,
  onFindChargers,
  onMyBookings,
  onMyReports,
  onHostListings,
  onHostBookings,
  onHostDashboard,
  onSignOut,
}: {
  role: 'Driver' | 'Host';
  profile: Profile;
  onFindChargers?: () => void;
  onMyBookings?: () => void;
  onMyReports?: () => void;
  onHostListings?: () => void;
  onHostBookings?: () => void;
  onHostDashboard?: () => void;
  onSignOut: () => Promise<void>;
}) {
  return (
    <Screen>
      <SimulationBanner />
      {onFindChargers && (
        <PrimaryButton label="Find chargers" onPress={onFindChargers} />
      )}
      {onMyBookings && (
        <SecondaryButton label="My bookings" onPress={onMyBookings} />
      )}
      {onMyReports && (
        <SecondaryButton label="My reports" onPress={onMyReports} />
      )}
      {onHostListings && (
        <PrimaryButton label="My chargers" onPress={onHostListings} />
      )}
      {onHostBookings && (
        <SecondaryButton label="Booking requests" onPress={onHostBookings} />
      )}
      {onHostDashboard && (
        <SecondaryButton label="Host dashboard" onPress={onHostDashboard} />
      )}
      <Text style={styles.title}>{role} home</Text>
      <Text style={styles.subtitle}>Hello, {profile.name}. This workspace is ready for the next phase.</Text>
      <SecondaryButton label="Sign out" onPress={() => void onSignOut()} />
    </Screen>
  );
}

export function RoleSwitcher({
  profile,
  onFindChargers,
  onMyBookings,
  onMyReports,
  onHostListings,
  onHostBookings,
  onHostDashboard,
  onSignOut,
}: {
  profile: Profile;
  onFindChargers: () => void;
  onMyBookings: () => void;
  onMyReports: () => void;
  onHostListings: () => void;
  onHostBookings: () => void;
  onHostDashboard: () => void;
  onSignOut: () => Promise<void>;
}) {
  const [selectedRole, setSelectedRole] = useState<'Driver' | 'Host'>('Driver');
  return (
    <Screen>
      <Text style={styles.title}>Choose a workspace</Text>
      <Text style={styles.subtitle}>You can switch roles at any time.</Text>
      <View style={styles.row}>
        <PrimaryButton label="Driver" onPress={() => setSelectedRole('Driver')} />
        <PrimaryButton label="Host" onPress={() => setSelectedRole('Host')} />
      </View>
      <HomeScreen
        role={selectedRole}
        profile={profile}
        onFindChargers={selectedRole === 'Driver' ? onFindChargers : undefined}
        onMyBookings={selectedRole === 'Driver' ? onMyBookings : undefined}
        onMyReports={selectedRole === 'Driver' ? onMyReports : undefined}
        onHostListings={selectedRole === 'Host' ? onHostListings : undefined}
        onHostBookings={selectedRole === 'Host' ? onHostBookings : undefined}
        onHostDashboard={selectedRole === 'Host' ? onHostDashboard : undefined}
        onSignOut={onSignOut}
      />
    </Screen>
  );
}

export function Screen({ children }: { children: React.ReactNode }) {
  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar style="dark" />
      <View style={styles.container}>{children}</View>
    </SafeAreaView>
  );
}

export function PrimaryButton({ label, onPress, disabled = false }: { label: string; onPress: () => void; disabled?: boolean }) {
  return (
    <Pressable disabled={disabled} onPress={onPress} style={[styles.button, disabled && styles.disabled]}>
      <Text style={styles.buttonText}>{label}</Text>
    </Pressable>
  );
}

export function SecondaryButton({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={styles.secondaryButton}>
      <Text style={styles.secondaryButtonText}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  safeArea: { backgroundColor: '#f7f9fc', flex: 1 },
  container: { flex: 1, justifyContent: 'center', padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 8 },
  subtitle: { color: '#526273', fontSize: 16, marginBottom: 24 },
  input: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 12, padding: 14 },
  button: { alignItems: 'center', backgroundColor: '#1261a0', borderRadius: 8, marginBottom: 12, padding: 14 },
  buttonText: { color: '#fff', fontSize: 16, fontWeight: '700' },
  secondaryButton: { alignItems: 'center', borderColor: '#1261a0', borderRadius: 8, borderWidth: 1, marginTop: 8, padding: 13 },
  secondaryButtonText: { color: '#1261a0', fontSize: 16, fontWeight: '600' },
  link: { color: '#1261a0', marginTop: 12, textAlign: 'center' },
  error: { color: '#b42318', marginBottom: 12 },
  placeholder: { color: '#526273', marginBottom: 24 },
  row: { gap: 12, marginBottom: 16 },
  disabled: { opacity: 0.6 },
});
