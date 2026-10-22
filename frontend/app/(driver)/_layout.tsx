import { Redirect, Stack } from 'expo-router';

import { LoadingScreen, useAppContext } from '../_layout';

export default function DriverLayout() {
  const { profileState } = useAppContext();

  if (!profileState || profileState.loading) {
    return <LoadingScreen label="Loading your profile..." />;
  }

  if (!profileState.profile?.is_driver) {
    return <Redirect href="/" />;
  }

  return <Stack />;
}
