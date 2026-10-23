import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { SimulationBanner } from '../../src/components/SimulationBanner';
import { messageFromError } from '../../src/lib/errors';
import { acceptBooking, listHostBookings, rejectBooking } from '../../src/lib/hostBookings';
import { Booking } from '../../src/lib/bookings';

export default function HostBookingsScreen() {
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try { setBookings(await listHostBookings()); } catch (loadError) { setError(messageFromError(loadError)); }
  };
  useEffect(() => { void load(); }, []);
  const decide = async (id: string, action: typeof acceptBooking) => {
    try { setError(null); await action(id); await load(); } catch (actionError) { setError(messageFromError(actionError)); }
  };
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Booking requests</Text>
      {error && <Text style={styles.error}>{error}</Text>}
      {bookings.length === 0 ? <Text style={styles.detail}>No bookings found.</Text> : bookings.map((booking) => (
        <View key={booking.id} style={styles.card}>
          <Text style={styles.status}>Status: {booking.status}</Text>
          <Text style={styles.detail}>{booking.start_time} to {booking.end_time}</Text>
          <SimulationBanner />
          <Text style={styles.detail}>Simulated estimated cost: INR {booking.simulated_estimated_cost}</Text>
          <Text style={styles.detail}>Simulated cancellation fee: INR {booking.simulated_cancellation_fee}</Text>
          {booking.status === 'pending' && <View style={styles.row}>
            <Pressable onPress={() => void decide(booking.id, acceptBooking)} style={styles.button}><Text style={styles.buttonText}>Accept</Text></Pressable>
            <Pressable onPress={() => void decide(booking.id, rejectBooking)} style={styles.reject}><Text style={styles.rejectText}>Reject</Text></Pressable>
          </View>}
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 16 },
  card: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 12, padding: 16 },
  status: { color: '#12304a', fontWeight: '700', marginBottom: 8 },
  detail: { color: '#526273', marginBottom: 8 },
  row: { flexDirection: 'row', gap: 10, marginTop: 8 },
  button: { backgroundColor: '#1261a0', borderRadius: 8, flex: 1, padding: 12 },
  buttonText: { color: '#fff', fontWeight: '700', textAlign: 'center' },
  reject: { borderColor: '#b42318', borderRadius: 8, borderWidth: 1, flex: 1, padding: 12 },
  rejectText: { color: '#b42318', fontWeight: '700', textAlign: 'center' },
  error: { color: '#b42318', marginBottom: 12 },
});
