import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert, TextInput } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, MemberCard, ContributionRow, AppHeader, AmountDisplay, Avatar } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime } from '../../utils/helpers';
import { Room, VoteResult, Cycle } from '../../types';

export default function ContributionsScreen() {
  const router = useRouter();
  const { selectedRoom } = useRooms();

  if (!selectedRoom) {
    return (
      <View style={styles.container}>
        <AppHeader title="Contributions" showBack onBack={() => router.back()} />
        <EmptyState title="No room selected" description="Select a room to view contributions." />
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Contributions" showBack onBack={() => router.back()} />
      <View style={styles.potCard}>
        <Text style={styles.potLabel}>Current Round Pot</Text>
        <Text style={styles.potAmount}>{formatCurrency(selectedRoom.currentPot)}</Text>
        <Text style={styles.potExpected}>Expected: {formatCurrency(selectedRoom.members.length * selectedRoom.contributionAmount)}</Text>
        <ProgressBar progress={selectedRoom.members.filter((m) => m.hasPaid).length} total={selectedRoom.members.length} />
      </View>
      <View style={styles.contributionsList}>
        {selectedRoom.members.map((member) => (
          <View key={member.id} style={styles.contributionRow}>
            <Avatar name={member.name} uri={member.avatar} size={36} />
            <View style={styles.contributionInfo}>
              <Text style={styles.contributionName}>{member.name}</Text>
              <Text style={styles.contributionAmount}>{formatCurrency(selectedRoom.contributionAmount)}</Text>
            </View>
            <StatusBadge
              label={member.hasReceived ? 'Received' : member.hasPaid ? 'Paid' : member.isEligible ? 'Eligible' : 'Pending'}
              type={member.hasReceived ? 'info' : member.hasPaid ? 'success' : member.isEligible ? 'success' : 'pending'}
            />
          </View>
        ))}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  potCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginHorizontal: Spacing.lg, marginBottom: Spacing.lg, alignItems: 'center' },
  potLabel: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: 4 },
  potAmount: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.primary, fontFamily: Typography.fontFamily.bold, marginBottom: 4 },
  potExpected: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: Spacing.md },
  contributionsList: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginHorizontal: Spacing.lg },
  contributionRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: Spacing.md, borderBottomWidth: 1, borderBottomColor: Colors.border },
  contributionInfo: { flex: 1, marginLeft: Spacing.md },
  contributionName: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  contributionAmount: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
});
