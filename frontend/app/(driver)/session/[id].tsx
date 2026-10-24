import { Link, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { ApiError } from '../../../src/lib/api';
import { messageFromError } from '../../../src/lib/errors';
import {
  BookingAccess,
  ChargingSession,
  finishSession,
  getAccess,
  getSession,
  startSession,
} from '../../../src/lib/sessions';
import { SimulationBanner } from '../../../src/components/SimulationBanner';

export default function SessionScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const bookingId = rawId?.trim();
  const [session, setSession] = useState<ChargingSession | null>(null);
  const [access, setAccess] = useState<BookingAccess | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!bookingId) {
      setError('Booking link is missing an id');
      setLoading(false);
      return;
    }
    let mounted = true;
    const loadSession = async () => {
      try {
        const loadedSession = await getSession(bookingId);
        if (mounted) setSession(loadedSession);
      } catch (loadError) {
        if (loadError instanceof ApiError && loadError.status === 404) {
          try {
            const loadedAccess = await getAccess(bookingId);
            if (mounted) setAccess(loadedAccess);
          } catch (accessError) {
            if (mounted) setError(messageFromError(accessError));
          }
        } else if (mounted) {
          setError(messageFromError(loadError));
        }
      } finally {
        if (mounted) setLoading(false);
      }
    };
    void loadSession();
    return () => {
      mounted = false;
    };
  }, [bookingId]);

  const runSessionAction = async (
    action: (id: string) => Promise<ChargingSession>,
  ) => {
    if (!bookingId) {
      setError('Booking link is missing an id');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setSession(await action(bookingId));
    } catch (actionError) {
      setError(messageFromError(actionError));
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <View style={styles.container}><ActivityIndicator color="#1261a0" size="large" /></View>;
  }
  if (error) {
    return <View style={styles.container}><Text style={styles.error}>{error}</Text></View>;
  }

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.scrollContent}>
        <Text style={styles.title}>Charging session</Text>
        <Link
          href={{ pathname: '/report', params: { booking_id: bookingId } }}
          style={styles.reportLink}
        >
          Report this booking
        </Link>
        {access && !session && (
          <View style={styles.accessBlock}>
            <Text style={styles.accessTitle}>Shown only to you for this confirmed booking.</Text>
            <Text style={styles.detail}>{access.private_address}</Text>
            <Text style={styles.detail}>
              Exact coordinates: {access.exact_latitude}, {access.exact_longitude}
            </Text>
            {access.access_instructions && (
              <Text style={styles.detail}>{access.access_instructions}</Text>
            )}
          </View>
        )}
        {session ? (
          <>
            <Text style={styles.status}>Status: {session.session_status}</Text>
            <SimulationBanner />
            <Text style={styles.simulated}>
              Simulated energy: {session.simulated_energy_kwh ?? '—'} kWh
            </Text>
            <Text style={styles.simulated}>
              Simulated cost: INR {session.simulated_cost}
            </Text>
            {session.session_status === 'running' && (
              <Pressable
                disabled={busy}
                onPress={() => void runSessionAction(finishSession)}
                style={styles.primaryButton}
              >
                <Text style={styles.primaryText}>{busy ? 'Finishing...' : 'Finish session'}</Text>
              </Pressable>
            )}
          </>
        ) : (
          <Pressable
            disabled={busy || access?.status !== 'confirmed'}
            onPress={() => void runSessionAction(startSession)}
            style={styles.primaryButton}
          >
            <Text style={styles.primaryText}>{busy ? 'Starting...' : 'Start session'}</Text>
          </Pressable>
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flex: 1 },
  scrollContent: { flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 20 },
  reportLink: { color: '#1261a0', fontWeight: '700', marginBottom: 12 },
  status: { color: '#12304a', fontSize: 18, fontWeight: '700', marginBottom: 14 },
  accessBlock: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 18, padding: 16 },
  accessTitle: { color: '#12304a', fontWeight: '700', marginBottom: 10 },
  detail: { color: '#526273', marginBottom: 8 },
  simulated: { color: '#12304a', fontSize: 17, fontWeight: '700', marginBottom: 8 },
  primaryButton: { backgroundColor: '#1261a0', borderRadius: 8, marginTop: 18, padding: 14 },
  primaryText: { color: '#fff', fontWeight: '700', textAlign: 'center' },
  error: { color: '#b42318', fontSize: 16 },
});
