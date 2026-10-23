import * as Location from 'expo-location';
import { Link } from 'expo-router';
import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { ApiError } from '../../src/lib/api';
import {
  NearbySearchResponse,
  NearbySearchParams,
  searchNearby,
} from '../../src/lib/discovery';
import { messageFromError } from '../../src/lib/errors';
import { resolveSearchOrigin } from '../../src/lib/location';
import { defaultWindow } from '../../src/lib/time';
import { SimulationBanner } from '../../src/components/SimulationBanner';

const CONNECTOR_OPTIONS = ['any', 'type1', 'type2', 'ccs2', 'chademo'] as const;
type ConnectorOption = (typeof CONNECTOR_OPTIONS)[number];

function parseNumber(value: string): number | undefined {
  if (value.trim() === '') return undefined;
  return Number(value);
}

export default function SearchScreen() {
  const [permission, setPermission] = useState<
    'granted' | 'denied' | 'undetermined'
  >('undetermined');
  const [position, setPosition] = useState<{ lat: number; lng: number } | null>(
    null,
  );
  const [manualLatitude, setManualLatitude] = useState('');
  const [manualLongitude, setManualLongitude] = useState('');
  const [manualVisible, setManualVisible] = useState(false);
  const [window, setWindow] = useState(defaultWindow(new Date()));
  const [radius, setRadius] = useState('5');
  const [connector, setConnector] = useState<ConnectorOption>('any');
  const [minPower, setMinPower] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [results, setResults] = useState<NearbySearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    const loadLocation = async () => {
      try {
        const response = await Location.requestForegroundPermissionsAsync();
        if (!mounted) return;
        const nextPermission = response.status === 'granted' ? 'granted' : 'denied';
        setPermission(nextPermission);
        if (nextPermission !== 'granted') return;

        try {
          const current = await Location.getCurrentPositionAsync({});
          if (mounted) {
            setPosition({
              lat: current.coords.latitude,
              lng: current.coords.longitude,
            });
          }
        } catch {
          if (mounted) setPosition(null);
        }
      } catch {
        if (mounted) {
          setPermission('denied');
          setPosition(null);
        }
      }
    };

    void loadLocation();
    return () => {
      mounted = false;
    };
  }, []);

  const manual =
    manualLatitude.trim() === '' && manualLongitude.trim() === ''
      ? null
      : {
          lat: Number(manualLatitude),
          lng: Number(manualLongitude),
        };
  const origin = resolveSearchOrigin({
    permission: manualVisible ? 'denied' : permission,
    position,
    manual,
  });
  const showManual = manualVisible || origin.source === 'none';

  const runSearch = async () => {
    setLoading(true);
    setError(null);
    setResults(null);
    try {
      const currentOrigin = resolveSearchOrigin({
        permission: manualVisible ? 'denied' : permission,
        position,
        manual,
      });
      if (currentOrigin.source === 'none') {
        throw new ApiError(422, 'Enter valid latitude and longitude coordinates.');
      }

      const params: NearbySearchParams = {
        lat: currentOrigin.lat,
        lng: currentOrigin.lng,
        radius_km: parseNumber(radius),
        min_power_kw: parseNumber(minPower),
        max_price: parseNumber(maxPrice),
        start_time: window.start_time,
        end_time: window.end_time,
      };
      if (connector !== 'any') {
        params.connector_type = connector;
      }

      setResults(await searchNearby(params));
    } catch (searchError) {
      setError(messageFromError(searchError));
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Find a charger</Text>
      <Link href="/bookings" style={styles.bookingsLink}>
        My bookings
      </Link>
      <Text style={styles.subtitle}>
        Search for available chargers around your location.
      </Text>

      <Text style={styles.sectionTitle}>Location</Text>
      <Text style={styles.status}>
        {origin.source === 'device'
          ? 'Using your location'
          : 'Location unavailable — enter coordinates'}
      </Text>
      {!showManual && (
        <Pressable onPress={() => setManualVisible(true)} style={styles.linkButton}>
          <Text style={styles.link}>Enter coordinates manually</Text>
        </Pressable>
      )}
      {showManual && (
        <View>
          <TextInput
            keyboardType="decimal-pad"
            onChangeText={setManualLatitude}
            placeholder="Latitude"
            style={styles.input}
            value={manualLatitude}
          />
          <TextInput
            keyboardType="decimal-pad"
            onChangeText={setManualLongitude}
            placeholder="Longitude"
            style={styles.input}
            value={manualLongitude}
          />
        </View>
      )}

      <Text style={styles.sectionTitle}>Time window</Text>
      <TextInput
        autoCapitalize="none"
        onChangeText={(start_time) => setWindow((current) => ({ ...current, start_time }))}
        style={styles.input}
        value={window.start_time}
      />
      <TextInput
        autoCapitalize="none"
        onChangeText={(end_time) => setWindow((current) => ({ ...current, end_time }))}
        style={styles.input}
        value={window.end_time}
      />

      <Text style={styles.sectionTitle}>Filters</Text>
      <TextInput
        keyboardType="decimal-pad"
        onChangeText={setRadius}
        placeholder="Radius (km)"
        style={styles.input}
        value={radius}
      />
      <View style={styles.connectorRow}>
        {CONNECTOR_OPTIONS.map((option) => (
          <Pressable
            key={option}
            onPress={() => setConnector(option)}
            style={[styles.connector, connector === option && styles.selectedConnector]}
          >
            <Text style={styles.connectorText}>{option}</Text>
          </Pressable>
        ))}
      </View>
      <TextInput
        keyboardType="decimal-pad"
        onChangeText={setMinPower}
        placeholder="Minimum power (kW)"
        style={styles.input}
        value={minPower}
      />
      <TextInput
        keyboardType="decimal-pad"
        onChangeText={setMaxPrice}
        placeholder="Maximum simulated price per hour"
        style={styles.input}
        value={maxPrice}
      />

      <Pressable onPress={() => void runSearch()} style={styles.searchButton}>
        <Text style={styles.searchButtonText}>Search</Text>
      </Pressable>

      {loading && <ActivityIndicator color="#1261a0" size="large" />}
      {error && <Text style={styles.error}>{error}</Text>}
      {results && (
        <View style={styles.results}>
          <SimulationBanner />
          {results.results.length === 0 ? (
            <Text style={styles.subtitle}>No chargers found</Text>
          ) : (
            results.results.map((result) => (
              <Link
                key={result.charger.id}
                href={{
                  pathname: '/charger/[id]',
                  params: {
                    id: result.charger.id,
                    start_time: window.start_time,
                    end_time: window.end_time,
                  },
                }}
                style={styles.cardLink}
              >
                <View style={styles.card}>
                <Text style={styles.cardTitle}>{result.charger.title}</Text>
                <Text style={styles.detail}>
                  {result.distance_km.toFixed(1)} km away
                </Text>
                <Text style={styles.price}>
                  {result.charger.currency} {result.charger.price_per_hour} per hour
                </Text>
                <Text style={styles.detail}>
                  {result.charger.power_kw} kW · {result.charger.connector_type}
                </Text>
                {result.reasons.map((reason) => (
                  <Text key={reason} style={styles.reason}>
                    • {reason}
                  </Text>
                ))}
                </View>
              </Link>
            ))
          )}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#f7f9fc', padding: 24 },
  title: { color: '#12304a', fontSize: 30, fontWeight: '700', marginBottom: 8 },
  subtitle: { color: '#526273', fontSize: 16, marginBottom: 20 },
  sectionTitle: { color: '#12304a', fontSize: 18, fontWeight: '700', marginBottom: 8, marginTop: 16 },
  status: { color: '#526273', marginBottom: 8 },
  linkButton: { marginBottom: 8 },
  bookingsLink: { color: '#1261a0', fontWeight: '600', marginBottom: 8 },
  link: { color: '#1261a0', fontWeight: '600' },
  input: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 10, padding: 12 },
  connectorRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 10 },
  connector: { borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, padding: 10 },
  selectedConnector: { backgroundColor: '#dcecf9', borderColor: '#1261a0' },
  connectorText: { color: '#12304a' },
  searchButton: { alignItems: 'center', backgroundColor: '#1261a0', borderRadius: 8, marginTop: 8, padding: 14 },
  searchButtonText: { color: '#fff', fontSize: 16, fontWeight: '700' },
  error: { color: '#b42318', marginTop: 16 },
  results: { marginTop: 24 },
  card: { backgroundColor: '#fff', borderColor: '#ccd6e0', borderRadius: 8, borderWidth: 1, marginBottom: 12, padding: 16 },
  cardLink: { marginBottom: 12 },
  cardTitle: { color: '#12304a', fontSize: 20, fontWeight: '700', marginBottom: 8 },
  detail: { color: '#526273', marginBottom: 6 },
  price: { color: '#12304a', fontSize: 16, fontWeight: '700', marginBottom: 6 },
  reason: { color: '#526273', marginTop: 4 },
});
