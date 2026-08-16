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

export default function CycleScreen() {
  const router = useRouter();
  const { selectedRoom, getCycle, startNewCycle, dissolveRoom } = useRooms();

  if (!selectedRoom) {
    return (
      <View style={styles.container}>
        <AppHeader title="Cycle" showBack onBack={() => router.back()} />
        <EmptyState title="No room selected" description="Select a room to view cycle progress." />
      </View>
    );
  }

  const cycle = getCycle(selectedRoom.id);
  const isAdmin = selectedRoom.adminId === useAuth().user?.id;
  const allCompleted = cycle ? cycle.rounds.every((r) => r.status === 'completed') : false;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Cycle Progress" showBack onBack={() => router.back()} />
      {!cycle ? (
        <EmptyState title="No cycle data" description="Cycle progress will appear here." />
      ) : (
        <View style={styles.cycleSection}>
          <View style={styles.cycleHeader}>
            <Text style={styles.cycleTitle}>Cycle {cycle.cycleNumber}</Text>
            <Text style={styles.cycleSubtitle}>{cycle.totalRounds} rounds total</Text>
          </View>

          <View style={styles.timeline}>
            {cycle.rounds.map((round, index) => (
              <View key={round.roundNumber} style={styles.timelineItem}>
                <View style={styles.timelineLine}>
                  <View style={[
                    styles.timelineDot,
                    round.status === 'completed' && styles.timelineDotCompleted,
                    round.status === 'active' && styles.timelineDotActive,
                  ]}>
                    {round.status === 'completed' && <Ionicons name="checkmark" size={16} color={Colors.white} />}
                    {round.status === 'active' && <Text style={styles.timelineDotText}>{round.roundNumber}</Text>}
                    {round.status === 'pending' && <Text style={styles.timelineDotTextPending}>{round.roundNumber}</Text>}
                  </View>
                  {index < cycle.rounds.length - 1 && (
                    <View style={[
                      styles.timelineConnector,
                      round.status === 'completed' && styles.timelineConnectorCompleted,
                    ]} />
                  )}
                </View>
                <View style={styles.timelineContent}>
                  <Text style={styles.timelineTitle}>
                    {round.status === 'completed' ? `Round ${round.roundNumber} — ${round.recipientName}` : `Round ${round.roundNumber} — ${round.status === 'active' ? 'Current' : 'Pending'}`}
                  </Text>
                  {round.payoutAmount && (
                    <Text style={styles.timelineAmount}>{formatCurrency(round.payoutAmount)}</Text>
                  )}
                  {round.payoutStatus && (
                    <StatusBadge label={round.payoutStatus === 'paid' ? 'Paid' : round.payoutStatus === 'processing' ? 'Processing' : 'Pending'} type={round.payoutStatus === 'paid' ? 'success' : round.payoutStatus === 'processing' ? 'info' : 'pending'} />
                  )}
                </View>
              </View>
            ))}
          </View>

          {allCompleted && (
            <View style={styles.completedSection}>
              <Text style={styles.completedTitle}>Cycle Completed</Text>
              <Text style={styles.completedText}>Every member has received their susu payout.</Text>
              <View style={styles.completedActions}>
                <PrimaryButton title="Start New Cycle" onPress={() => { startNewCycle(selectedRoom.id); Alert.alert('New Cycle', 'A new cycle has started.'); }} />
                {isAdmin && (
                  <SecondaryButton title="Dissolve Room" onPress={() => {
                    Alert.alert('Dissolve Room', 'Are you sure you want to dissolve this room? This action is available only after the current cycle is completed.', [
                      { text: 'Cancel', style: 'cancel' },
                      { text: 'Dissolve', style: 'destructive', onPress: () => { dissolveRoom(selectedRoom.id); router.back(); } },
                    ]);
                  }} variant="outline" style={styles.dissolveButton} />
                )}
              </View>
            </View>
          )}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  cycleSection: { paddingHorizontal: Spacing.lg },
  cycleHeader: { marginBottom: Spacing.xl },
  cycleTitle: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold },
  cycleSubtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  timeline: { marginBottom: Spacing.xxl },
  timelineItem: { flexDirection: 'row', marginBottom: Spacing.lg },
  timelineLine: { width: 40, alignItems: 'center' },
  timelineDot: { width: 32, height: 32, borderRadius: 16, alignItems: 'center', justifyContent: 'center', borderWidth: 2, borderColor: Colors.border },
  timelineDotCompleted: { backgroundColor: Colors.success, borderColor: Colors.success },
  timelineDotActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  timelineDotText: { fontSize: Typography.fontSize.sm, fontWeight: Typography.fontWeight.bold, color: Colors.white, fontFamily: Typography.fontFamily.bold },
  timelineDotTextPending: { fontSize: Typography.fontSize.sm, fontWeight: Typography.fontWeight.bold, color: Colors.textTertiary, fontFamily: Typography.fontFamily.bold },
  timelineConnector: { width: 2, flex: 1, backgroundColor: Colors.border, marginVertical: Spacing.xs },
  timelineConnectorCompleted: { backgroundColor: Colors.success },
  timelineContent: { flex: 1, paddingBottom: Spacing.md },
  timelineTitle: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium, marginBottom: 4 },
  timelineAmount: { fontSize: Typography.fontSize.sm, color: Colors.success, fontWeight: Typography.fontWeight.bold, fontFamily: Typography.fontFamily.bold, marginBottom: 4 },
  completedSection: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.xl, ...Shadows.md, alignItems: 'center' },
  completedTitle: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.success, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.sm },
  completedText: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, textAlign: 'center', marginBottom: Spacing.xl, fontFamily: Typography.fontFamily.regular },
  completedActions: { flexDirection: 'row', gap: Spacing.md, width: '100%' },
  dissolveButton: { flex: 1 },
});
