import { Redirect, Stack } from 'expo-router';

import { LoadingScreen, useAppContext } from '../_layout';

export default function HostLayout() {
  const { profileState } = useAppContext();

  if (!profileState || profileState.loading) {
    return <LoadingScreen label="Loading your profile..." />;
  }

  if (!profileState.profile?.is_host) {
    return <Redirect href="/" />;
  }

  return <Stack />;
}
