import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput } from 'react-native';

import { SimulationBanner } from '../../../src/components/SimulationBanner';
import { messageFromError } from '../../../src/lib/errors';
import { createCharger, CreateChargerBody, HostCharger } from '../../../src/lib/hostChargers';

const CONNECTORS = ['type1', 'type2', 'ccs2', 'chademo'] as const;

export default function NewChargerScreen() {
  const router = useRouter();
  const [form, setForm] = useState<CreateChargerBody>({
    title: '', description: '', latitude: 0, longitude: 0, private_address: '',
    connector_type: 'type2', power_kw: 0, price_per_hour: 0, access_instructions: '',
  });
  const [text, setText] = useState({ latitude: '0', longitude: '0', power_kw: '', price_per_hour: '' });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const update = (key: keyof CreateChargerBody, value: string) => {
    setForm((current) => ({ ...current, [key]: value }));
  };
  const submit = async () => {
    setBusy(true); setError(null);
    try {
      const created: HostCharger = await createCharger(form);
      router.replace({ pathname: '/(host)/charger/[id]', params: { id: created.id } });
    } catch (submitError) { setError(messageFromError(submitError)); } finally { setBusy(false); }
  };
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Add charger</Text>
      <SimulationBanner />
      <TextInput placeholder="Title" style={styles.input} value={form.title} onChangeText={(value) => update('title', value)} />
      <TextInput placeholder="Description" style={styles.input} value={form.description ?? ''} onChangeText={(value) => update('description', value)} />
      <TextInput keyboardType="decimal-pad" placeholder="Latitude" style={styles.input} value={text.latitude} onChangeText={(value) => { setText({ ...text, latitude: value }); setForm({ ...form, latitude: Number(value) }); }} />
      <TextInput keyboardType="decimal-pad" placeholder="Longitude" style={styles.input} value={text.longitude} onChangeText={(value) => { setText({ ...text, longitude: value }); setForm({ ...form, longitude: Number(value) }); }} />
      <TextInput placeholder="Private address" style={styles.input} value={form.private_address} onChangeText={(value) => update('private_address', value)} />
      <Text style={styles.label}>Connector type: {form.connector_type}</Text>
      {CONNECTORS.map((option) => <Pressable key={option} onPress={() => setForm({ ...form, connector_type: option })} style={styles.option}><Text>{option}</Text></Pressable>)}
      <TextInput keyboardType="decimal-pad" placeholder="Power (kW)" style={styles.input} value={text.power_kw} onChangeText={(value) => { setText({ ...text, power_kw: value }); setForm({ ...form, power_kw: Number(value) }); }} />
      <TextInput keyboardType="decimal-pad" placeholder="Simulated price per hour" style={styles.input} value={text.price_per_hour} onChangeText={(value) => { setText({ ...text, price_per_hour: value }); setForm({ ...form, price_per_hour: Number(value) }); }} />
      <TextInput placeholder="Access instructions" style={styles.input} value={form.access_instructions ?? ''} onChangeText={(value) => update('access_instructions', value)} />
      {error && <Text style={styles.error}>{error}</Text>}
      <Pressable disabled={busy} onPress={() => void submit()} style={styles.button}><Text style={styles.buttonText}>{busy ? 'Saving...' : 'Create charger'}</Text></Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 16 },
  label: { color: '#526273', marginBottom: 8 },
  input: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 10, padding: 12 },
  option: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 8, padding: 10 },
  button: { backgroundColor: '#1261a0', borderRadius: 8, marginTop: 14, padding: 14 },
  buttonText: { color: '#fff', fontWeight: '700', textAlign: 'center' },
  error: { color: '#b42318', marginTop: 12 },
});
