import { useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';

import { SimulationBanner } from '../../src/components/SimulationBanner';
import { messageFromError } from '../../src/lib/errors';
import { HostCharger } from '../../src/lib/hostChargers';
import { HostEarnings, getEarnings, listBookingHistory, listDashboardChargers, listUpcomingBookings } from '../../src/lib/hostDashboard';
import { Booking } from '../../src/lib/bookings';

export default function HostDashboardScreen() {
  const [chargers, setChargers] = useState<HostCharger[]>([]);
  const [upcoming, setUpcoming] = useState<Booking[]>([]);
  const [history, setHistory] = useState<Booking[]>([]);
  const [earnings, setEarnings] = useState<HostEarnings | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([listDashboardChargers(), listUpcomingBookings(), listBookingHistory(), getEarnings()])
      .then(([loadedChargers, loadedUpcoming, loadedHistory, loadedEarnings]) => {
        setChargers(loadedChargers); setUpcoming(loadedUpcoming); setHistory(loadedHistory); setEarnings(loadedEarnings);
      })
      .catch((loadError) => setError(messageFromError(loadError)));
  }, []);
  if (!earnings && !error) return <View style={styles.container}><ActivityIndicator color="#1261a0" size="large" /></View>;
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Host dashboard</Text>
      {error && <Text style={styles.error}>{error}</Text>}
      <Text style={styles.section}>Chargers ({chargers.length})</Text>
      {chargers.map((charger) => <Text key={charger.id} style={styles.detail}>{charger.title} · {charger.status}</Text>)}
      <Text style={styles.section}>Upcoming bookings ({upcoming.length})</Text>
      {upcoming.map((booking) => <Text key={booking.id} style={styles.detail}>{booking.start_time} · {booking.status}</Text>)}
      <Text style={styles.section}>History ({history.length})</Text>
      {history.map((booking) => <Text key={booking.id} style={styles.detail}>{booking.start_time} · {booking.status}</Text>)}
      {earnings && <View><Text style={styles.section}>Earnings</Text><SimulationBanner /><Text style={styles.earnings}>Simulated earnings: {earnings.currency} {earnings.simulated_earnings}</Text><Text style={styles.detail}>Eligible bookings: {earnings.eligible_booking_count}</Text><Text style={styles.detail}>{earnings.note}</Text></View>}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 16 },
  section: { color: '#12304a', fontSize: 20, fontWeight: '700', marginBottom: 8, marginTop: 16 },
  detail: { color: '#526273', marginBottom: 8 },
  earnings: { color: '#12304a', fontSize: 18, fontWeight: '700', marginBottom: 8 },
  error: { color: '#b42318', marginBottom: 12 },
});
