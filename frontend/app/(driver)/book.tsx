import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  ScrollView,
  Text,
  TextInput,
  View,
} from 'react-native';

import { messageFromError } from '../../src/lib/errors';
import { Booking, createBooking } from '../../src/lib/bookings';
import { createVehicle, listVehicles, Vehicle } from '../../src/lib/vehicles';
import { SimulationBanner } from '../../src/components/SimulationBanner';

const CONNECTORS = ['type1', 'type2', 'ccs2', 'chademo'] as const;

export default function BookingScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ charger_id: string; start: string; end: string }>();
  const chargerId = Array.isArray(params.charger_id) ? params.charger_id[0] : params.charger_id;
  const start = Array.isArray(params.start) ? params.start[0] : params.start;
  const end = Array.isArray(params.end) ? params.end[0] : params.end;
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [selectedVehicle, setSelectedVehicle] = useState<string | null>(null);
  const [model, setModel] = useState('');
  const [connector, setConnector] = useState<Vehicle['connector_type']>('type2');
  const [booking, setBooking] = useState<Booking | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listVehicles()
      .then((loadedVehicles) => {
        setVehicles(loadedVehicles);
        setSelectedVehicle(loadedVehicles[0]?.id ?? null);
      })
      .catch((loadError) => {
        setError(messageFromError(loadError));
      })
      .finally(() => setLoading(false));
  }, []);

  const addVehicle = async () => {
    setError(null);
    try {
      const vehicle = await createVehicle({ vehicle_model: model.trim(), connector_type: connector });
      setVehicles((current) => [...current, vehicle]);
      setSelectedVehicle(vehicle.id);
      setModel('');
    } catch (createError) {
      setError(messageFromError(createError));
    }
  };

  const confirm = async () => {
    if (!chargerId || !start || !end || !selectedVehicle) {
      setError('Select a vehicle before confirming.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const created = await createBooking({
        charger_id: chargerId,
        vehicle_id: selectedVehicle,
        start_time: start,
        end_time: end,
      });
      setBooking(created);
      router.push('/bookings');
    } catch (createError) {
      setError(messageFromError(createError));
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <View style={styles.container}><ActivityIndicator color="#1261a0" size="large" /></View>;
  }

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.scrollContent}>
        <Text style={styles.title}>Book charger</Text>
        <Text style={styles.subtitle}>{start} to {end}</Text>
        <SimulationBanner />
        <Text style={styles.estimate}>
          Simulated estimated cost: INR {booking?.simulated_estimated_cost ?? '—'}
        </Text>
        {vehicles.length > 0 && (
          <View>
            <Text style={styles.sectionTitle}>Vehicle</Text>
            {vehicles.map((vehicle) => (
              <Pressable
                key={vehicle.id}
                onPress={() => setSelectedVehicle(vehicle.id)}
                style={[styles.vehicle, selectedVehicle === vehicle.id && styles.selectedVehicle]}
              >
                <Text>{vehicle.vehicle_model} · {vehicle.connector_type}</Text>
              </Pressable>
            ))}
          </View>
        )}
        <Text style={styles.sectionTitle}>Add vehicle</Text>
        <TextInput onChangeText={setModel} placeholder="Vehicle model" style={styles.input} value={model} />
        <View style={styles.connectorRow}>
          {CONNECTORS.map((option) => (
            <Pressable key={option} onPress={() => setConnector(option)} style={[styles.connector, connector === option && styles.selectedVehicle]}>
              <Text>{option}</Text>
            </Pressable>
          ))}
        </View>
        <Pressable onPress={() => void addVehicle()} style={styles.secondaryButton}>
          <Text style={styles.secondaryText}>Add vehicle</Text>
        </Pressable>
        <Pressable disabled={busy || !selectedVehicle} onPress={() => void confirm()} style={styles.primaryButton}>
          <Text style={styles.primaryText}>{busy ? 'Confirming...' : 'Confirm booking'}</Text>
        </Pressable>
        {error && <Text style={styles.error}>{error}</Text>}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flex: 1 },
  scrollContent: { flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 8 },
  subtitle: { color: '#526273', marginBottom: 16 },
  estimate: { color: '#12304a', fontSize: 18, fontWeight: '700', marginBottom: 16 },
  sectionTitle: { color: '#12304a', fontSize: 18, fontWeight: '700', marginBottom: 10, marginTop: 14 },
  vehicle: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 8, padding: 12 },
  selectedVehicle: { backgroundColor: '#dcecf9', borderColor: '#1261a0' },
  input: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 10, padding: 12 },
  connectorRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  connector: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, padding: 10 },
  secondaryButton: { borderColor: '#1261a0', borderRadius: 8, borderWidth: 1, marginTop: 14, padding: 13 },
  secondaryText: { color: '#1261a0', fontWeight: '700', textAlign: 'center' },
  primaryButton: { backgroundColor: '#1261a0', borderRadius: 8, marginTop: 12, padding: 14 },
  primaryText: { color: '#fff', fontWeight: '700', textAlign: 'center' },
  error: { color: '#b42318', marginTop: 14 },
});
