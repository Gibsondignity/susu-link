import { Stack } from 'expo-router';
import { AuthProvider } from '../context/AuthContext';
import { RoomProvider } from '../context/RoomContext';
import { Colors } from '../constants/theme';

export default function RootLayout() {
  return (
    <AuthProvider>
      <RoomProvider>
        <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: Colors.background } }}>
          <Stack.Screen name="(auth)/welcome" />
          <Stack.Screen name="(auth)/login" />
          <Stack.Screen name="(auth)/register" />
          <Stack.Screen name="(auth)/otp" />
          <Stack.Screen name="(auth)/verify-identity" />
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="room/create" options={{ headerShown: true, title: 'Create Room' }} />
          <Stack.Screen name="room/join" options={{ headerShown: true, title: 'Join Room' }} />
          <Stack.Screen name="room/[id]" options={{ headerShown: false }} />
          <Stack.Screen name="room/members" options={{ headerShown: true, title: 'Members' }} />
          <Stack.Screen name="room/contributions" options={{ headerShown: true, title: 'Contributions' }} />
          <Stack.Screen name="room/vote" options={{ headerShown: true, title: 'Vote' }} />
          <Stack.Screen name="room/results" options={{ headerShown: true, title: 'Results' }} />
          <Stack.Screen name="room/cycle" options={{ headerShown: true, title: 'Cycle Progress' }} />
          <Stack.Screen name="room/manage" options={{ headerShown: true, title: 'Manage Room' }} />
          <Stack.Screen name="room/join-requests" options={{ headerShown: true, title: 'Join Requests' }} />
          <Stack.Screen name="payment/contribute" options={{ headerShown: true, title: 'Make Contribution' }} />
          <Stack.Screen name="payment/success" options={{ headerShown: false }} />
          <Stack.Screen name="payment/receipt" options={{ headerShown: true, title: 'Receipt' }} />
          <Stack.Screen name="profile/verification" options={{ headerShown: true, title: 'Verification' }} />
          <Stack.Screen name="profile/payment-accounts" options={{ headerShown: true, title: 'Payment Accounts' }} />
          <Stack.Screen name="profile/security" options={{ headerShown: true, title: 'Security' }} />
          <Stack.Screen name="profile/support" options={{ headerShown: true, title: 'Help & Support' }} />
          <Stack.Screen name="profile/dispute" options={{ headerShown: true, title: 'Report Dispute' }} />
        </Stack>
      </RoomProvider>
    </AuthProvider>
  );
}
