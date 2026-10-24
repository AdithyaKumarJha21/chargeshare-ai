import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput } from 'react-native';

import { messageFromError } from '../../src/lib/errors';
import { createReview } from '../../src/lib/reviews';

export default function ReviewScreen() {
  const params = useLocalSearchParams<{ booking_id: string }>();
  const bookingId = Array.isArray(params.booking_id) ? params.booking_id[0] : params.booking_id;
  const [rating, setRating] = useState<number | null>(null);
  const [comment, setComment] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    if (rating === null) {
      setError('Select a rating from 1 to 5.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await createReview(bookingId ?? '', {
        rating,
        ...(comment ? { comment } : {}),
      });
      setSuccess(true);
    } catch (submitError) {
      setError(messageFromError(submitError));
    } finally {
      setBusy(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Leave a review</Text>
      <Text style={styles.subtitle}>Rate your completed charging booking.</Text>
      <Text style={styles.section}>Rating</Text>
      <Text style={styles.ratingRow}>
        {[1, 2, 3, 4, 5].map((value) => (
          <Text
            key={value}
            onPress={() => setRating(value)}
            style={[styles.rating, rating === value && styles.selectedRating]}
          >
            {value}
          </Text>
        ))}
      </Text>
      <TextInput
        maxLength={500}
        multiline
        onChangeText={setComment}
        placeholder="Comment (optional)"
        style={styles.input}
        value={comment}
      />
      {success && <Text style={styles.success}>Review submitted.</Text>}
      {error && <Text style={styles.error}>{error}</Text>}
      {!success && (
        <Pressable disabled={busy} onPress={() => void submit()} style={styles.button}>
          <Text style={styles.buttonText}>{busy ? 'Submitting...' : 'Submit review'}</Text>
        </Pressable>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 8 },
  subtitle: { color: '#526273', fontSize: 16, marginBottom: 18 },
  section: { color: '#12304a', fontSize: 18, fontWeight: '700', marginBottom: 10 },
  ratingRow: { flexDirection: 'row', marginBottom: 18 },
  rating: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginRight: 8, padding: 12 },
  selectedRating: { backgroundColor: '#dcecf9', borderColor: '#1261a0' },
  input: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, minHeight: 120, padding: 12, textAlignVertical: 'top' },
  button: { backgroundColor: '#1261a0', borderRadius: 8, marginTop: 14, padding: 14 },
  buttonText: { color: '#fff', fontWeight: '700', textAlign: 'center' },
  success: { color: '#16704a', marginTop: 14 },
  error: { color: '#b42318', marginTop: 14 },
});
