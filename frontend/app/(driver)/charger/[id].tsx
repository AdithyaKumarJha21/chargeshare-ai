import { useLocalSearchParams, Link } from 'expo-router';
import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { Charger, getAvailability, getCharger } from '../../../src/lib/chargers';
import { messageFromError } from '../../../src/lib/errors';
import { SimulationBanner } from '../../../src/components/SimulationBanner';
import { VERIFICATION_NOTE, verificationLabel } from '../../../src/lib/verification';

type Slot = { start_time: string; end_time: string };

export default function ChargerDetailScreen() {
  const params = useLocalSearchParams<{
    id: string;
    start_time: string;
    end_time: string;
  }>();
  const idValue = Array.isArray(params.id) ? params.id[0] : params.id;
  const id = idValue?.trim();
  const start = Array.isArray(params.start_time)
    ? params.start_time[0]
    : params.start_time;
  const end = Array.isArray(params.end_time)
    ? params.end_time[0]
    : params.end_time;
  const [charger, setCharger] = useState<Charger | null>(null);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) {
      setError('Charger link is missing an id');
      return;
    }
    if (!start || !end) {
      setError('The charger search window is missing.');
      return;
    }
    let mounted = true;
    Promise.all([getCharger(id), getAvailability(id, start, end)])
      .then(([loadedCharger, availability]) => {
        if (!mounted) return;
        setCharger(loadedCharger);
        setSlots(availability.slots);
      })
      .catch((loadError) => {
        if (!mounted) return;
        setError(messageFromError(loadError));
      });
    return () => {
      mounted = false;
    };
  }, [id, start, end]);

  if (error) {
    return <View style={styles.container}><Text style={styles.error}>{error}</Text></View>;
  }
  if (!charger) {
    return <View style={styles.container}><ActivityIndicator color="#1261a0" size="large" /></View>;
  }

  return (
    <View style={styles.container}>
      <Text style={styles.title}>{charger.title}</Text>
      <Text style={styles.verification}>
        {verificationLabel(charger.verification_status)}
      </Text>
      <Text style={styles.verificationNote}>{VERIFICATION_NOTE}</Text>
      {charger.description && <Text style={styles.subtitle}>{charger.description}</Text>}
      <Link
        href={{ pathname: '/report', params: { charger_id: id } }}
        style={styles.actionLink}
      >
        Report this charger
      </Link>
      <Link href="/reports" style={styles.actionLink}>My reports</Link>
      <Text style={styles.detail}>
        Approximate location: {charger.public_latitude}, {charger.public_longitude}
      </Text>
      <Text style={styles.detail}>
        {charger.connector_type} · {charger.power_kw} kW
      </Text>
      <SimulationBanner />
      <Text style={styles.price}>
        {charger.currency} {charger.price_per_hour} per hour
      </Text>
      <Text style={styles.sectionTitle}>Available slots</Text>
      {slots.length === 0 ? (
        <Text style={styles.subtitle}>No available slots for this window.</Text>
      ) : (
        slots.map((slot) => (
          <Link
            key={`${slot.start_time}-${slot.end_time}`}
            href={{
              pathname: '/book',
              params: { charger_id: id, start: slot.start_time, end: slot.end_time },
            }}
            style={styles.slot}
          >
            <Text style={styles.slotText}>
              {slot.start_time} to {slot.end_time}
            </Text>
            <Text style={styles.linkText}>Book this slot</Text>
          </Link>
        ))
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flex: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 8 },
  verification: { color: '#12304a', fontWeight: '700', marginBottom: 4 },
  verificationNote: { color: '#526273', fontSize: 12, marginBottom: 10 },
  subtitle: { color: '#526273', fontSize: 16, marginBottom: 16 },
  actionLink: { color: '#1261a0', fontWeight: '700', marginBottom: 10 },
  detail: { color: '#526273', marginBottom: 8 },
  sectionTitle: { color: '#12304a', fontSize: 20, fontWeight: '700', marginBottom: 12, marginTop: 20 },
  price: { color: '#12304a', fontSize: 18, fontWeight: '700', marginBottom: 8 },
  slot: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 12, padding: 14 },
  slotText: { color: '#526273', marginBottom: 8 },
  linkText: { color: '#1261a0', fontWeight: '700' },
  error: { color: '#b42318', fontSize: 16 },
});
