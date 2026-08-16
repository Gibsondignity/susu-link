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

export default function ManageRoomScreen() {
  const router = useRouter();
  const { selectedRoom, rooms, startVoting, closeVoting } = useRooms();
  const { user } = useAuth();

  if (!selectedRoom) {
    return (
      <View style={styles.container}>
        <AppHeader title="Manage Room" showBack onBack={() => router.back()} />
        <EmptyState title="No room selected" description="Select a room to manage." />
      </View>
    );
  }

  const isAdmin = selectedRoom.adminId === user?.id;
  const pendingRequests = selectedRoom.joinRequests.filter((r) => r.status === 'pending');
  const room = rooms.find((r) => r.id === selectedRoom.id) || selectedRoom;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Manage Room" showBack onBack={() => router.back()} />
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Members</Text>
        <View style={styles.membersPreview}>
          {room.members.map((member) => (
            <MemberCard key={member.id} member={member} style={{ marginBottom: Spacing.sm }} />
          ))}
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Actions</Text>
        <View style={styles.actionsList}>
          <TouchableOpacity style={styles.actionItem} onPress={() => router.push(`/room/${room.id}/join-requests`)}>
            <Ionicons name="person-add" size={22} color={Colors.primary} />
            <Text style={styles.actionText}>Join Requests</Text>
            {pendingRequests.length > 0 && <View style={styles.badge}><Text style={styles.badgeText}>{pendingRequests.length}</Text></View>}
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.actionItem} onPress={() => {}}>
            <Ionicons name="people" size={22} color={Colors.primary} />
            <Text style={styles.actionText}>Invite Members</Text>
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.actionItem} onPress={() => {}}>
            <Ionicons name="copy" size={22} color={Colors.primary} />
            <Text style={styles.actionText}>Copy Invitation Code</Text>
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.actionItem} onPress={() => {}}>
            <Ionicons name="share-social" size={22} color={Colors.primary} />
            <Text style={styles.actionText}>Share Invitation Link</Text>
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.actionItem} onPress={() => router.push(`/room/${room.id}/vote`)}>
            <Ionicons name="checkmark-circle" size={22} color={Colors.primary} />
            <Text style={styles.actionText}>Start Voting</Text>
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.actionItem} onPress={() => {
            Alert.alert('Voting Closed', 'Voting has been closed. Results are being processed.', [{ text: 'OK' }]);
          }}>
            <Ionicons name="close-circle" size={22} color={Colors.primary} />
            <Text style={styles.actionText}>Close Voting</Text>
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.actionItem} onPress={() => router.push(`/room/${room.id}/results`)}>
            <Ionicons name="trophy" size={22} color={Colors.primary} />
            <Text style={styles.actionText}>View Voting Results</Text>
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.actionItem} onPress={() => router.push(`/room/${room.id}/cycle`)}>
            <Ionicons name="time" size={22} color={Colors.primary} />
            <Text style={styles.actionText}>View Room Activity</Text>
          </TouchableOpacity>
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Restricted Actions</Text>
        <View style={styles.restrictedList}>
          <View style={styles.restrictedItem}>
            <Ionicons name="ban" size={20} color={Colors.textTertiary} />
            <Text style={styles.restrictedText}>Manually select payout recipient (Not allowed)</Text>
          </View>
          <View style={styles.restrictedItem}>
            <Ionicons name="ban" size={20} color={Colors.textTertiary} />
            <Text style={styles.restrictedText}>Change voting results (Not allowed)</Text>
          </View>
          <View style={styles.restrictedItem}>
            <Ionicons name="ban" size={20} color={Colors.textTertiary} />
            <Text style={styles.restrictedText}>Change contribution amount during active cycle (Not allowed)</Text>
          </View>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  section: { paddingHorizontal: Spacing.lg, marginBottom: Spacing.xl },
  sectionTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.md },
  membersPreview: { marginBottom: Spacing.md },
  actionsList: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, ...Shadows.sm },
  actionItem: { flexDirection: 'row', alignItems: 'center', padding: Spacing.md, gap: Spacing.md },
  actionText: { flex: 1, fontSize: Typography.fontSize.md, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  badge: { backgroundColor: Colors.primary, paddingHorizontal: Spacing.sm, paddingVertical: 2, borderRadius: BorderRadius.round },
  badgeText: { color: Colors.white, fontSize: Typography.fontSize.xs, fontWeight: Typography.fontWeight.bold, fontFamily: Typography.fontFamily.bold },
  divider: { height: 1, backgroundColor: Colors.border, marginLeft: Spacing.md + 22 },
  restrictedList: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.sm },
  restrictedItem: { flexDirection: 'row', alignItems: 'center', gap: Spacing.md, paddingVertical: Spacing.sm },
  restrictedText: { flex: 1, fontSize: Typography.fontSize.sm, color: Colors.textTertiary, fontFamily: Typography.fontFamily.regular },
});
