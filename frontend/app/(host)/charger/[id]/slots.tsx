import { useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput } from 'react-native';

import { messageFromError } from '../../../../src/lib/errors';
import { createSlot, deleteSlot, HostSlot, listMySlots } from '../../../../src/lib/hostSlots';

export default function HostSlotsScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const chargerId = Array.isArray(params.id) ? params.id[0] : params.id;
  const [slots, setSlots] = useState<HostSlot[]>([]);
  const [start_time, setStart] = useState('');
  const [end_time, setEnd] = useState('');
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    if (!chargerId) { setError('Charger link is missing an id'); return; }
    listMySlots(chargerId).then(setSlots).catch((loadError) => setError(messageFromError(loadError)));
  };
  useEffect(load, [chargerId]);
  const add = async () => {
    if (!chargerId) return;
    try { setError(null); const slot = await createSlot(chargerId, { start_time, end_time }); setSlots((current) => [...current, slot]); }
    catch (addError) { setError(messageFromError(addError)); }
  };
  const remove = async (slotId: string) => {
    if (!chargerId) return;
    try { await deleteSlot(chargerId, slotId); setSlots((current) => current.filter((slot) => slot.id !== slotId)); }
    catch (removeError) { setError(messageFromError(removeError)); }
  };
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Availability</Text>
      {slots.map((slot) => <Text key={slot.id} style={styles.slot}>{slot.start_time} to {slot.end_time} <Text onPress={() => void remove(slot.id)} style={styles.delete}>Delete</Text></Text>)}
      <TextInput autoCapitalize="none" placeholder="Start time (ISO)" style={styles.input} value={start_time} onChangeText={setStart} />
      <TextInput autoCapitalize="none" placeholder="End time (ISO)" style={styles.input} value={end_time} onChangeText={setEnd} />
      {error && <Text style={styles.error}>{error}</Text>}
      <Pressable onPress={() => void add()} style={styles.button}><Text style={styles.buttonText}>Add slot</Text></Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', flexGrow: 1, padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 16 },
  slot: { backgroundColor: '#fff', color: '#526273', marginBottom: 10, padding: 12 },
  delete: { color: '#b42318', fontWeight: '700' },
  input: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 10, padding: 12 },
  button: { backgroundColor: '#1261a0', borderRadius: 8, padding: 14 },
  buttonText: { color: '#fff', fontWeight: '700', textAlign: 'center' },
  error: { color: '#b42318', marginBottom: 12 },
});
