import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput } from 'react-native';

import { messageFromError } from '../../src/lib/errors';
import { createReport } from '../../src/lib/reports';

export default function ReportScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ charger_id?: string; booking_id?: string }>();
  const chargerId = Array.isArray(params.charger_id) ? params.charger_id[0] : params.charger_id;
  const bookingId = Array.isArray(params.booking_id) ? params.booking_id[0] : params.booking_id;
  const [reason, setReason] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      await createReport({
        ...(chargerId ? { charger_id: chargerId } : {}),
        ...(bookingId ? { booking_id: bookingId } : {}),
        reason,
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
      <Text style={styles.title}>{bookingId ? 'Report booking' : 'Report charger'}</Text>
      <Text style={styles.subtitle}>Describe the issue for ChargeShare to review.</Text>
      <TextInput
        maxLength={500}
        multiline
        onChangeText={setReason}
        placeholder="Reason"
        style={styles.input}
        value={reason}
      />
      {success && <Text style={styles.success}>Report submitted.</Text>}
      {error && <Text style={styles.error}>{error}</Text>}
      {!success && (
        <Pressable disabled={busy} onPress={() => void submit()} style={styles.button}>
          <Text style={styles.buttonText}>{busy ? 'Submitting...' : 'Submit report'}</Text>
        </Pressable>
      )}
      <Pressable onPress={() => router.push('/reports')} style={styles.linkButton}>
        <Text style={styles.link}>My reports</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 8 },
  subtitle: { color: '#526273', fontSize: 16, marginBottom: 18 },
  input: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, minHeight: 140, padding: 12, textAlignVertical: 'top' },
  button: { backgroundColor: '#1261a0', borderRadius: 8, marginTop: 14, padding: 14 },
  buttonText: { color: '#fff', fontWeight: '700', textAlign: 'center' },
  linkButton: { marginTop: 14 },
  link: { color: '#1261a0', fontWeight: '700' },
  success: { color: '#16704a', marginTop: 14 },
  error: { color: '#b42318', marginTop: 14 },
});
