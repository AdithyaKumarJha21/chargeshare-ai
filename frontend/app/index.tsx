import { useRouter } from 'expo-router';

import { useAppContext, HomeScreen, LoadingScreen, MessageScreen, RoleSwitcher } from './_layout';

export default function Index() {
  const { profileError, profileState, retryProfile, signOut } = useAppContext();
  const router = useRouter();

  if (!profileState || profileState.loading) {
    return <LoadingScreen label="Loading your profile..." />;
  }

  if (profileError) {
    return (
      <MessageScreen
        message={profileError}
        actionLabel="Try again"
        onAction={() => void retryProfile()}
        onSignOut={signOut}
        title="Unable to load your profile"
      />
    );
  }

  if (profileState.profile === null && profileState.profileNotReady && !profileState.loading) {
    return (
      <MessageScreen
        message="Your profile is not ready yet. Please try again."
        actionLabel="Retry profile"
        onAction={() => void retryProfile()}
        onSignOut={signOut}
        title="Almost ready"
      />
    );
  }

  const { profile } = profileState;
  if (profile === null) {
    return <LoadingScreen label="Loading your profile..." />;
  }
  if (profile.is_driver && profile.is_host) {
    return <RoleSwitcher profile={profile} onSignOut={signOut} />;
  }
  if (profile.is_driver) {
    return (
      <HomeScreen
        role="Driver"
        profile={profile}
        onFindChargers={() => router.push('/search')}
        onMyBookings={() => router.push('/bookings')}
        onSignOut={signOut}
      />
    );
  }
  if (profile.is_host) {
    return (
      <HomeScreen
        role="Host"
        profile={profile}
        onHostListings={() => router.push('/(host)')}
        onHostBookings={() => router.push('/(host)/bookings')}
        onHostDashboard={() => router.push('/(host)/dashboard')}
        onSignOut={signOut}
      />
    );
  }
  return (
    <MessageScreen
      message="Your account has no active role. Choose a role to continue."
      actionLabel="Enable driver role"
      onAction={() => undefined}
      onSignOut={signOut}
    />
  );
}
