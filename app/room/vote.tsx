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

export default function VoteScreen() {
  const router = useRouter();
  const { selectedRoom, submitVote, startVoting } = useRooms();
  const { user } = useAuth();

  if (!selectedRoom) {
    return (
      <View style={styles.container}>
        <AppHeader title="Vote" showBack onBack={() => router.back()} />
        <EmptyState title="No room selected" description="Select a room to vote." />
      </View>
    );
  }

  const eligibleMembers = selectedRoom.members.filter((m) => m.isEligible && !m.hasReceived);
  const currentMember = selectedRoom.members.find((m) => m.userId === user?.id);
  const hasVoted = !!selectedRoom.userVote;

  const handleVote = async (candidateId: string) => {
    if (hasVoted) {
      Alert.alert('Vote Submitted', 'You have already voted in this round.');
      return;
    }
    if (!currentMember?.hasPaid && !currentMember?.hasReceived) {
      Alert.alert('Cannot Vote', 'You must contribute before voting.');
      return;
    }
    Alert.alert('Confirm Vote', 'Are you sure you want to submit your vote?', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Vote', onPress: async () => {
        await submitVote(selectedRoom.id, candidateId);
        Alert.alert('Vote Submitted', 'Your vote has been recorded.');
      }},
    ]);
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Vote" showBack onBack={() => router.back()} />
      <Text style={styles.title}>Vote for Round {selectedRoom.currentRound} Recipient</Text>
      <Text style={styles.subtitle}>The following members are eligible to receive this round's payout.</Text>

      {hasVoted && (
        <View style={styles.votedNotice}>
          <Ionicons name="checkmark-circle" size={20} color={Colors.success} />
          <Text style={styles.votedText}>Vote Submitted</Text>
        </View>
      )}

      {eligibleMembers.length === 0 ? (
        <EmptyState title="No eligible members" description="All members have received their payout or voting has not started." />
      ) : (
        <View style={styles.list}>
          {eligibleMembers.map((member) => (
            <MemberCard
              key={member.id}
              member={member}
              onPress={() => handleVote(member.id)}
            />
          ))}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  title: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, paddingHorizontal: Spacing.lg, marginBottom: Spacing.sm },
  subtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, paddingHorizontal: Spacing.lg, marginBottom: Spacing.xl },
  votedNotice: { flexDirection: 'row', alignItems: 'center', backgroundColor: Colors.successLight, padding: Spacing.md, borderRadius: BorderRadius.md, marginHorizontal: Spacing.lg, marginBottom: Spacing.lg, gap: Spacing.sm },
  votedText: { color: Colors.success, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.medium },
  list: { paddingHorizontal: Spacing.lg },
});
