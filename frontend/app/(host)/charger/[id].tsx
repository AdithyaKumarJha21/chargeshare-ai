import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput } from 'react-native';

import { SimulationBanner } from '../../../src/components/SimulationBanner';
import { messageFromError } from '../../../src/lib/errors';
import { getMyCharger, HostCharger, updateMyCharger, deactivateCharger } from '../../../src/lib/hostChargers';

export default function EditChargerScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const id = Array.isArray(params.id) ? params.id[0] : params.id;
  const [charger, setCharger] = useState<HostCharger | null>(null);
  const [form, setForm] = useState<Partial<HostCharger>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!id) { setError('Charger link is missing an id'); return; }
    getMyCharger(id).then((loaded) => { setCharger(loaded); setForm(loaded); }).catch((loadError) => setError(messageFromError(loadError)));
  }, [id]);

  const save = async () => {
    if (!id) return;
    setBusy(true); setError(null);
    try { setCharger(await updateMyCharger(id, { title: form.title, description: form.description, latitude: form.exact_latitude, longitude: form.exact_longitude, private_address: form.private_address, connector_type: form.connector_type, power_kw: form.power_kw, price_per_hour: form.price_per_hour, access_instructions: form.access_instructions })); }
    catch (saveError) { setError(messageFromError(saveError)); } finally { setBusy(false); }
  };
  const deactivate = async () => {
    if (!id) return;
    setBusy(true); setError(null);
    try { setCharger(await deactivateCharger(id)); } catch (deactivateError) { setError(messageFromError(deactivateError)); } finally { setBusy(false); }
  };
  if (!charger) return <ScrollView contentContainerStyle={styles.container}>{error ? <Text style={styles.error}>{error}</Text> : <ActivityIndicator color="#1261a0" size="large" />}</ScrollView>;
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Edit charger</Text>
      <SimulationBanner />
      {(['title', 'description', 'private_address', 'access_instructions'] as const).map((key) => <TextInput key={key} placeholder={key} style={styles.input} value={String(form[key] ?? '')} onChangeText={(value) => setForm({ ...form, [key]: value })} />)}
      <TextInput keyboardType="decimal-pad" placeholder="Latitude" style={styles.input} value={String(form.exact_latitude ?? '')} onChangeText={(value) => setForm({ ...form, exact_latitude: Number(value) })} />
      <TextInput keyboardType="decimal-pad" placeholder="Longitude" style={styles.input} value={String(form.exact_longitude ?? '')} onChangeText={(value) => setForm({ ...form, exact_longitude: Number(value) })} />
      <TextInput keyboardType="decimal-pad" placeholder="Power (kW)" style={styles.input} value={String(form.power_kw ?? '')} onChangeText={(value) => setForm({ ...form, power_kw: Number(value) })} />
      <TextInput keyboardType="decimal-pad" placeholder="Simulated price per hour" style={styles.input} value={String(form.price_per_hour ?? '')} onChangeText={(value) => setForm({ ...form, price_per_hour: Number(value) })} />
      <Text style={styles.detail}>Simulated price: {charger.currency} {charger.price_per_hour} per hour</Text>
      <Text style={styles.detail}>Connector: {charger.connector_type}</Text>
      {error && <Text style={styles.error}>{error}</Text>}
      <Pressable disabled={busy} onPress={() => void save()} style={styles.button}><Text style={styles.buttonText}>{busy ? 'Saving...' : 'Save changes'}</Text></Pressable>
      <Pressable disabled={busy} onPress={() => void deactivate()} style={styles.deactivate}><Text style={styles.deactivateText}>Deactivate</Text></Pressable>
      <Pressable onPress={() => router.push({ pathname: '/(host)/charger/[id]/slots', params: { id } })} style={styles.linkButton}><Text style={styles.link}>Manage availability</Text></Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 16 },
  input: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 10, padding: 12 },
  detail: { color: '#526273', marginBottom: 8 },
  button: { backgroundColor: '#1261a0', borderRadius: 8, marginTop: 12, padding: 14 },
  buttonText: { color: '#fff', fontWeight: '700', textAlign: 'center' },
  deactivate: { borderColor: '#b42318', borderRadius: 8, borderWidth: 1, marginTop: 12, padding: 14 },
  deactivateText: { color: '#b42318', fontWeight: '700', textAlign: 'center' },
  linkButton: { marginTop: 14 },
  link: { color: '#1261a0', fontWeight: '700' },
  error: { color: '#b42318', marginBottom: 12 },
});
