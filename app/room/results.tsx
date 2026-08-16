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

export default function ResultsScreen() {
  const router = useRouter();
  const { selectedRoom } = useRooms();

  if (!selectedRoom) {
    return (
      <View style={styles.container}>
        <AppHeader title="Results" showBack onBack={() => router.back()} />
        <EmptyState title="No room selected" description="Select a room to view results." />
      </View>
    );
  }

  const voteResult = useRooms().getVoteResult(selectedRoom.id);
  const maxVotes = voteResult ? Math.max(...voteResult.results.map((r) => r.votes)) : 0;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Results" showBack onBack={() => router.back()} />
      {!voteResult ? (
        <EmptyState title="No results yet" description="Voting results will appear here after voting closes." />
      ) : (
        <View style={styles.resultSection}>
          <View style={styles.winnerCard}>
            <Text style={styles.winnerLabel}>Round {voteResult.round} Result</Text>
            <Text style={styles.winnerName}>{voteResult.winnerName}</Text>
            <Text style={styles.winnerVotes}>{voteResult.votesReceived} of {voteResult.totalVotes} votes</Text>
            <Text style={styles.winnerPayout}>{formatCurrency(voteResult.payoutAmount)}</Text>
            <StatusBadge label={voteResult.status === 'paid' ? 'Paid' : 'Payout Processing'} type={voteResult.status === 'paid' ? 'success' : 'info'} />
          </View>

          <Text style={styles.resultsTitle}>Voting Results</Text>
          <View style={styles.resultsList}>
            {voteResult.results.map((result) => (
              <View key={result.candidateId} style={styles.resultRow}>
                <View style={styles.resultInfo}>
                  <Text style={styles.resultName}>{result.candidateName}</Text>
                  <Text style={styles.resultVotes}>{result.votes} votes</Text>
                </View>
                <View style={styles.resultBarContainer}>
                  <View style={[styles.resultBar, { width: maxVotes > 0 ? `${(result.votes / maxVotes) * 100}%` : '0%' }]} />
                </View>
              </View>
            ))}
          </View>

          <TouchableOpacity style={styles.auditButton}>
            <Ionicons name="document-text" size={20} color={Colors.primary} />
            <Text style={styles.auditText}>View Audit Details</Text>
          </TouchableOpacity>
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  resultSection: { paddingHorizontal: Spacing.lg },
  winnerCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.xl, ...Shadows.md, alignItems: 'center', marginBottom: Spacing.xl },
  winnerLabel: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: Spacing.sm },
  winnerName: { fontSize: Typography.fontSize.xxxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.sm },
  winnerVotes: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: Spacing.md },
  winnerPayout: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.success, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.md },
  resultsTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.md },
  resultsList: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginBottom: Spacing.lg },
  resultRow: { marginBottom: Spacing.lg },
  resultInfo: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: Spacing.sm },
  resultName: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  resultVotes: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  resultBarContainer: { height: 8, backgroundColor: Colors.border, borderRadius: BorderRadius.round, overflow: 'hidden' },
  resultBar: { height: '100%', backgroundColor: Colors.primary, borderRadius: BorderRadius.round },
  auditButton: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: Spacing.sm, padding: Spacing.md, backgroundColor: Colors.surface, borderRadius: BorderRadius.md, borderWidth: 1, borderColor: Colors.border },
  auditText: { color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.medium },
});
