import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert, TextInput } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, MemberCard, ContributionRow, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime } from '../../utils/helpers';
import { Room, VoteResult, Cycle } from '../../types';

export default function JoinRoomScreen() {
  const router = useRouter();
  const { rooms, joinRoom } = useRooms();
  const [code, setCode] = useState('');
  const [foundRoom, setFoundRoom] = useState<Room | null>(null);
  const [joining, setJoining] = useState(false);
  const [error, setError] = useState('');

  const handleFindRoom = () => {
    setError('');
    const room = rooms.find((r) => r.code.toLowerCase() === code.toLowerCase().trim());
    if (room) {
      setFoundRoom(room);
    } else {
      setError('Room not found. Please check the code and try again.');
    }
  };

  const handleRequestJoin = async () => {
    if (!foundRoom) return;
    setJoining(true);
    await joinRoom(foundRoom.id);
    setJoining(false);
    Alert.alert('Request Sent', 'Your request to join the room has been sent to the admin.', [
      { text: 'OK', onPress: () => router.back() },
    ]);
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Join Room" showBack onBack={() => router.back()} />
      <View style={styles.form}>
        <Text style={styles.title}>Join a Susu Room</Text>
        <Text style={styles.subtitle}>Enter the room code shared by the admin to join.</Text>

        <View style={styles.codeRow}>
          <InputField
            placeholder="MAK-8245"
            value={code}
            onChangeText={setCode}
            autoCapitalize="characters"
            containerStyle={{ flex: 1 }}
            error={error}
          />
          <PrimaryButton title="Find" onPress={handleFindRoom} style={styles.findButton} />
        </View>

        {foundRoom && (
          <View style={styles.previewCard}>
            <Text style={styles.previewTitle}>Room Found</Text>
            <View style={styles.previewRow}>
              <Text style={styles.previewLabel}>Room</Text>
              <Text style={styles.previewValue}>{foundRoom.name}</Text>
            </View>
            <View style={styles.previewRow}>
              <Text style={styles.previewLabel}>Admin</Text>
              <Text style={styles.previewValue}>{foundRoom.adminName}</Text>
            </View>
            <View style={styles.previewRow}>
              <Text style={styles.previewLabel}>Members</Text>
              <Text style={styles.previewValue}>{foundRoom.members.length} / {foundRoom.maxMembers}</Text>
            </View>
            <View style={styles.previewRow}>
              <Text style={styles.previewLabel}>Contribution</Text>
              <Text style={styles.previewValue}>{formatCurrency(foundRoom.contributionAmount)} {foundRoom.frequency}</Text>
            </View>
            <View style={styles.previewRow}>
              <Text style={styles.previewLabel}>Status</Text>
              <StatusBadge label={foundRoom.status === 'active' ? 'Active' : foundRoom.status === 'forming' ? 'Accepting Members' : 'Completed'} type={foundRoom.status === 'active' ? 'success' : foundRoom.status === 'forming' ? 'info' : 'pending'} />
            </View>

            <PrimaryButton title="Request to Join" onPress={handleRequestJoin} loading={joining} style={styles.joinButton} />
          </View>
        )}

        <View style={styles.orDivider}>
          <View style={styles.orLine} />
          <Text style={styles.orText}>or</Text>
          <View style={styles.orLine} />
        </View>

        <TouchableOpacity style={styles.inviteCard}>
          <Ionicons name="link" size={24} color={Colors.primary} />
          <View style={styles.inviteInfo}>
            <Text style={styles.inviteTitle}>Join with Invitation Link</Text>
            <Text style={styles.inviteText}>Tap the invitation link sent to you by the admin.</Text>
          </View>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  form: { padding: Spacing.lg },
  title: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.sm },
  subtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: Spacing.xl },
  codeRow: { flexDirection: 'row', alignItems: 'flex-end', gap: Spacing.sm, marginBottom: Spacing.lg },
  findButton: { marginBottom: Spacing.sm },
  previewCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginBottom: Spacing.lg },
  previewTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.md },
  previewRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: Spacing.sm },
  previewLabel: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  previewValue: { fontSize: Typography.fontSize.sm, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  joinButton: { marginTop: Spacing.md },
  orDivider: { flexDirection: 'row', alignItems: 'center', marginVertical: Spacing.xl },
  orLine: { flex: 1, height: 1, backgroundColor: Colors.border },
  orText: { marginHorizontal: Spacing.md, color: Colors.textTertiary, fontSize: Typography.fontSize.sm },
  inviteCard: { flexDirection: 'row', alignItems: 'center', backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.sm, gap: Spacing.md },
  inviteInfo: { flex: 1 },
  inviteTitle: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium, marginBottom: 4 },
  inviteText: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
});
