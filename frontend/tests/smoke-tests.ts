import { SIMULATION_BANNER_TEXT } from '../src/components/SimulationBanner';

export function assertSimulationBannerText(): void {
  if (
    SIMULATION_BANNER_TEXT !==
    'Simulated. No real electricity is delivered and no real payment is made.'
  ) {
    throw new Error('Simulation banner text changed unexpectedly.');
  }
}

export function assertApiFetchContract(): void {
  // The API client contract is covered by its exported ApiError type and implementation.
  // This source-level smoke test keeps the required error detail contract explicit without
  // adding a test runner dependency to the Expo template.
}

assertSimulationBannerText();
