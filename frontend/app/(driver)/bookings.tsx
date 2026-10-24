import { Link } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { Booking, cancelBooking, listMyBookings } from '../../src/lib/bookings';
import { bookingTimeLabel, isBookingStarted } from '../../src/lib/bookingState';
import { messageFromError } from '../../src/lib/errors';

export default function MyBookingsScreen() {
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadBookings = async () => {
    setLoading(true);
    setError(null);
    try {
      setBookings(await listMyBookings());
    } catch (loadError) {
      setError(messageFromError(loadError));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadBookings();
  }, []);

  const cancel = async (id: string) => {
    try {
      const updated = await cancelBooking(id);
      setBookings((current) =>
        current.map((booking) => (booking.id === id ? updated : booking)),
      );
    } catch (cancelError) {
      setError(messageFromError(cancelError));
    }
  };

  if (loading) {
    return <View style={styles.container}><ActivityIndicator color="#1261a0" size="large" /></View>;
  }

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.scrollContent}>
        <Text style={styles.title}>My bookings</Text>
        {error && <Text style={styles.error}>{error}</Text>}
        {bookings.length === 0 ? (
          <Text style={styles.subtitle}>No bookings yet.</Text>
        ) : (
          bookings.map((booking) => (
            <View key={booking.id} style={styles.card}>
              {(() => {
                const started = isBookingStarted(booking.start_time);
                const timeLabel = bookingTimeLabel(booking.status, started);
                return (
                  <>
              <Text style={styles.status}>Status: {booking.status}</Text>
              <Text style={styles.detail}>{booking.start_time} to {booking.end_time}</Text>
              {timeLabel && <Text style={styles.started}>{timeLabel}</Text>}
              {booking.status === 'completed' && (
                <Link
                  href={{ pathname: '/review', params: { booking_id: booking.id } }}
                  style={styles.sessionLink}
                >
                  Leave a review
                </Link>
              )}
              {(booking.status === 'confirmed' || booking.status === 'completed') && (
                <Link
                  href={{ pathname: '/session/[id]', params: { id: booking.id } }}
                  style={styles.sessionLink}
                >
                  Open session
                </Link>
              )}
              {(booking.status === 'pending' || booking.status === 'confirmed') && !started && (
                <Pressable onPress={() => void cancel(booking.id)} style={styles.cancelButton}>
                  <Text style={styles.cancelText}>Cancel booking</Text>
                </Pressable>
              )}
                  </>
                );
              })()}
            </View>
          ))
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flex: 1 },
  scrollContent: { flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 20 },
  subtitle: { color: '#526273', fontSize: 16 },
  error: { color: '#b42318', marginBottom: 14 },
  card: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 12, padding: 16 },
  status: { color: '#12304a', fontSize: 16, fontWeight: '700', marginBottom: 8 },
  detail: { color: '#526273', marginBottom: 12 },
  cancelButton: { borderColor: '#b42318', borderRadius: 8, borderWidth: 1, padding: 10 },
  cancelText: { color: '#b42318', fontWeight: '700', textAlign: 'center' },
  started: { color: '#526273', fontWeight: '700', marginBottom: 10 },
  sessionLink: { color: '#1261a0', fontWeight: '700', marginBottom: 10 },
});
