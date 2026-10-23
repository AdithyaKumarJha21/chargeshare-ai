import { Link } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { messageFromError } from '../../src/lib/errors';
import { HostCharger, listMyChargers } from '../../src/lib/hostChargers';
import { SimulationBanner } from '../../src/components/SimulationBanner';

export default function HostListingsScreen() {
  const [chargers, setChargers] = useState<HostCharger[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listMyChargers()
      .then(setChargers)
      .catch((loadError) => setError(messageFromError(loadError)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <View style={styles.container}><ActivityIndicator color="#1261a0" size="large" /></View>;

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>My chargers</Text>
      <Link href="/(host)/charger/new" style={styles.link}>Add charger</Link>
      {error && <Text style={styles.error}>{error}</Text>}
      {chargers.length === 0 ? <Text style={styles.detail}>No chargers yet.</Text> : chargers.map((charger) => (
        <View key={charger.id} style={styles.card}>
          <Text style={styles.cardTitle}>{charger.title}</Text>
          <Text style={styles.detail}>Status: {charger.status}</Text>
          <SimulationBanner />
          <Text style={styles.detail}>Simulated price: {charger.currency} {charger.price_per_hour} per hour</Text>
          <Text style={styles.detail}>{charger.power_kw} kW · {charger.connector_type}</Text>
          <View style={styles.row}>
            <Link href={{ pathname: '/(host)/charger/[id]', params: { id: charger.id } }} style={styles.link}>Edit</Link>
            <Link href={{ pathname: '/(host)/charger/[id]/slots', params: { id: charger.id } }} style={styles.link}>Availability</Link>
          </View>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 16 },
  card: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 12, padding: 16 },
  cardTitle: { color: '#12304a', fontSize: 20, fontWeight: '700', marginBottom: 8 },
  detail: { color: '#526273', marginBottom: 8 },
  link: { color: '#1261a0', fontWeight: '700', marginBottom: 12 },
  row: { flexDirection: 'row', gap: 20 },
  error: { color: '#b42318', marginBottom: 12 },
});
