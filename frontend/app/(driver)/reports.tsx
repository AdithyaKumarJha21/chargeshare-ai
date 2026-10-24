import { useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';

import { messageFromError } from '../../src/lib/errors';
import { listMyReports, Report } from '../../src/lib/reports';

export default function MyReportsScreen() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listMyReports()
      .then(setReports)
      .catch((loadError) => setError(messageFromError(loadError)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <View style={styles.container}><ActivityIndicator color="#1261a0" size="large" /></View>;
  }

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>My reports</Text>
      {error && <Text style={styles.error}>{error}</Text>}
      {!error && reports.length === 0 && <Text style={styles.detail}>No reports yet.</Text>}
      {reports.map((report) => (
        <View key={report.id} style={styles.card}>
          <Text style={styles.status}>Status: {report.status}</Text>
          <Text style={styles.detail}>
            Subject: {report.booking_id ? `Booking ${report.booking_id}` : `Charger ${report.charger_id}`}
          </Text>
          <Text style={styles.detail}>{report.reason}</Text>
          <Text style={styles.date}>{report.created_at}</Text>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 18 },
  card: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 12, padding: 16 },
  status: { color: '#12304a', fontWeight: '700', marginBottom: 8 },
  detail: { color: '#526273', marginBottom: 8 },
  date: { color: '#526273', fontSize: 12 },
  error: { color: '#b42318', marginBottom: 12 },
});
