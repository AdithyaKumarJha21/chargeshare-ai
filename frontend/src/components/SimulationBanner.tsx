import { StyleSheet, Text, View } from 'react-native';

export const SIMULATION_BANNER_TEXT =
  'Simulated. No real electricity is delivered and no real payment is made.';

export function SimulationBanner() {
  return (
    <View accessibilityRole="alert" style={styles.banner}>
      <Text style={styles.text}>{SIMULATION_BANNER_TEXT}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: '#fff3cd',
    borderColor: '#e0ad00',
    borderRadius: 8,
    borderWidth: 1,
    marginBottom: 20,
    padding: 12,
  },
  text: {
    color: '#664d03',
    fontWeight: '600',
    textAlign: 'center',
  },
});
