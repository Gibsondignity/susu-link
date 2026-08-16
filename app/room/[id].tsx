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

export default function RoomDetailsScreen() {
  const router = useRouter();
  const { id } = useLocalSearchParams<{ id: string }>();
  const { rooms, selectedRoom, setSelectedRoom } = useRooms();
  const { user } = useAuth();
  const room = selectedRoom?.id === id ? selectedRoom : rooms.find((r) => r.id === id);

  React.useEffect(() => {
    if (!selectedRoom && room) {
      setSelectedRoom(room);
    }
  }, [selectedRoom, room, setSelectedRoom]);

  if (!room) {
    return (
      <View style={styles.container}>
        <AppHeader title="Room" showBack onBack={() => router.back()} />
        <EmptyState title="Room not found" description="The room you are looking for does not exist." />
      </View>
    );
  }

  const isAdmin = room.adminId === user?.id;
  const eligibleMembers = room.members.filter((m) => m.isEligible && !m.hasReceived);
  const allPaid = room.members.length > 0 && room.members.every((m) => m.hasPaid || m.hasReceived);

  const tabs = [
    { id: 'overview', label: 'Overview', screen: 'overview' },
    { id: 'members', label: 'Members', screen: 'members' },
    { id: 'contributions', label: 'Contributions', screen: 'contributions' },
    { id: 'voting', label: 'Voting', screen: 'vote' },
  ];
  const [activeTab, setActiveTab] = useState('overview');

  const renderOverview = () => (
    <View style={styles.section}>
      <View style={styles.roundCard}>
        <Text style={styles.roundLabel}>Current Round</Text>
        <Text style={styles.roundNumber}>Round {room.currentRound} of {room.totalRounds}</Text>
        <Text style={styles.deadline}>Contribution deadline: {room.contributionDay || 'Daily'}</Text>
        <Text style={styles.potAmount}>{formatCurrency(room.currentPot)}</Text>
        <Text style={styles.potLabel}>Current Pot</Text>
      </View>

      <View style={styles.contributionProgress}>
        <Text style={styles.progressLabel}>Contribution Progress</Text>
        <Text style={styles.progressText}>{room.members.filter((m) => m.hasPaid).length} of {room.members.length} paid</Text>
        <ProgressBar progress={room.members.filter((m) => m.hasPaid).length} total={room.members.length} />
      </View>

      {allPaid && room.status === 'active' && (
        <PrimaryButton title="Start Voting" onPress={() => router.push(`/room/${room.id}/vote`)} style={styles.actionButton} />
      )}

      {room.members.some((m) => m.userId === user?.id && !m.hasPaid && room.status === 'active') && (
        <PrimaryButton title="Make Contribution" onPress={() => router.push(`/payment/contribute?roomId=${room.id}`)} style={styles.actionButton} />
      )}

      {isAdmin && room.status === 'active' && (
        <SecondaryButton title="Manage Room" onPress={() => router.push(`/room/manage?roomId=${room.id}`)} style={styles.actionButton} />
      )}

      <TouchableOpacity style={styles.cycleButton} onPress={() => router.push(`/room/${room.id}/cycle`)}>
        <Ionicons name="time" size={20} color={Colors.primary} />
        <Text style={styles.cycleButtonText}>View Cycle Progress</Text>
      </TouchableOpacity>
    </View>
  );

  const renderMembers = () => (
    <View style={styles.section}>
      {room.members.map((member) => (
        <MemberCard key={member.id} member={member} />
      ))}
    </View>
  );

  const renderContributions = () => (
    <View style={styles.section}>
      <View style={styles.potCard}>
        <Text style={styles.potLabel}>Current Round Pot</Text>
        <Text style={styles.potAmount}>{formatCurrency(room.currentPot)}</Text>
        <Text style={styles.potExpected}>Expected: {formatCurrency(room.members.length * room.contributionAmount)}</Text>
        <ProgressBar progress={room.members.filter((m) => m.hasPaid).length} total={room.members.length} />
      </View>
      <View style={styles.contributionsList}>
        {room.members.map((member) => {
          const status = member.hasReceived ? 'received' : member.hasPaid ? 'paid' : member.isEligible ? 'eligible' : 'pending';
          return (
            <View key={member.id} style={styles.contributionRow}>
              <Avatar name={member.name} uri={member.avatar} size={36} />
              <View style={styles.contributionInfo}>
                <Text style={styles.contributionName}>{member.name}</Text>
                <Text style={styles.contributionAmount}>{formatCurrency(room.contributionAmount)}</Text>
              </View>
              <StatusBadge label={status === 'paid' ? 'Paid' : status === 'received' ? 'Received' : status === 'eligible' ? 'Eligible' : 'Pending'} type={status as any} />
            </View>
          );
        })}
      </View>
    </View>
  );

  const renderVoting = () => (
    <View style={styles.section}>
      {eligibleMembers.length === 0 ? (
        <EmptyState title="No eligible members" description="All members have received their payout or voting has not started." />
      ) : (
        <>
          <Text style={styles.votingInfo}>The following members are eligible to receive this round's payout.</Text>
          {eligibleMembers.map((member) => (
            <MemberCard
              key={member.id}
              member={member}
              onPress={() => {
                if (room.userVote) {
                  Alert.alert('Vote Submitted', 'You have already voted in this round.');
                  return;
                }
                Alert.alert('Confirm Vote', `Vote for ${member.name}?`, [
                  { text: 'Cancel', style: 'cancel' },
                  { text: 'Vote', onPress: async () => {
                    await useRooms().submitVote(room.id, member.id);
                    Alert.alert('Vote Submitted', `You voted for ${member.name}.`);
                  }},
                ]);
              }}
            />
          ))}
        </>
      )}
    </View>
  );

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader
        title={room.name}
        showBack
        onBack={() => { setSelectedRoom(null); router.back(); }}
        rightComponent={
          <View style={styles.headerRight}>
            <TouchableOpacity onPress={() => {}} style={styles.headerIcon}>
              <Ionicons name="share-social" size={22} color={Colors.text} />
            </TouchableOpacity>
            <TouchableOpacity onPress={() => {}} style={styles.headerIcon}>
              <Ionicons name="copy" size={22} color={Colors.text} />
            </TouchableOpacity>
          </View>
        }
      />

      <View style={styles.roomHeader}>
        <Text style={styles.roomCode}>{room.code}</Text>
        {isAdmin && <StatusBadge label="Admin" type="info" />}
        <StatusBadge label={room.status === 'active' ? 'Active' : room.status === 'forming' ? 'Forming' : 'Completed'} type={room.status === 'active' ? 'success' : room.status === 'forming' ? 'info' : 'pending'} />
      </View>

      <View style={styles.summaryCard}>
        <View style={styles.summaryRow}>
          <View style={styles.summaryItem}>
            <Text style={styles.summaryLabel}>Contribution</Text>
            <Text style={styles.summaryValue}>{formatCurrency(room.contributionAmount)}</Text>
          </View>
          <View style={styles.summaryItem}>
            <Text style={styles.summaryLabel}>Members</Text>
            <Text style={styles.summaryValue}>{room.members.length} / {room.maxMembers}</Text>
          </View>
          <View style={styles.summaryItem}>
            <Text style={styles.summaryLabel}>Frequency</Text>
            <Text style={styles.summaryValue}>{room.frequency === 'daily' ? 'Daily' : `Weekly · ${room.contributionDay}`}</Text>
          </View>
        </View>
        <View style={styles.potRow}>
          <View>
            <Text style={styles.potLabelSmall}>Current Pot</Text>
            <Text style={styles.potValue}>{formatCurrency(room.currentPot)}</Text>
          </View>
          <View style={styles.roundProgress}>
            <Text style={styles.roundText}>Round {room.currentRound} of {room.totalRounds}</Text>
            <View style={styles.miniProgress}>
              <View style={[styles.miniProgressFill, { width: room.totalRounds > 0 ? `${(room.currentRound / room.totalRounds) * 100}%` : '0%' }]} />
            </View>
          </View>
        </View>
      </View>

      <View style={styles.tabs}>
        {tabs.map((tab) => (
          <TouchableOpacity
            key={tab.id}
            style={[styles.tab, activeTab === tab.id && styles.activeTab]}
            onPress={() => setActiveTab(tab.id)}
          >
            <Text style={[styles.tabText, activeTab === tab.id && styles.activeTabText]}>{tab.label}</Text>
            {activeTab === tab.id && <View style={styles.tabIndicator} />}
          </TouchableOpacity>
        ))}
      </View>

      {activeTab === 'overview' && renderOverview()}
      {activeTab === 'members' && renderMembers()}
      {activeTab === 'contributions' && renderContributions()}
      {activeTab === 'voting' && renderVoting()}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  headerRight: { flexDirection: 'row', gap: Spacing.md },
  headerIcon: { padding: Spacing.sm },
  roomHeader: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm, paddingHorizontal: Spacing.lg, marginBottom: Spacing.md },
  roomCode: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  summaryCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, marginHorizontal: Spacing.lg, marginBottom: Spacing.lg, ...Shadows.md },
  summaryRow: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: Spacing.lg },
  summaryItem: { alignItems: 'center' },
  summaryLabel: { fontSize: Typography.fontSize.xs, color: Colors.textTertiary, marginBottom: 4, fontFamily: Typography.fontFamily.regular },
  summaryValue: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold },
  potRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingTop: Spacing.md, borderTopWidth: 1, borderTopColor: Colors.border },
  potLabelSmall: { fontSize: Typography.fontSize.xs, color: Colors.textTertiary, fontFamily: Typography.fontFamily.regular },
  potValue: { fontSize: Typography.fontSize.xl, fontWeight: Typography.fontWeight.bold, color: Colors.primary, fontFamily: Typography.fontFamily.bold, marginTop: 2 },
  roundProgress: { alignItems: 'flex-end' },
  roundText: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, marginBottom: 4, fontFamily: Typography.fontFamily.medium },
  miniProgress: { width: 100, height: 6, backgroundColor: Colors.border, borderRadius: BorderRadius.round, overflow: 'hidden' },
  miniProgressFill: { height: '100%', backgroundColor: Colors.primary, borderRadius: BorderRadius.round },
  tabs: { flexDirection: 'row', backgroundColor: Colors.surface, marginHorizontal: Spacing.lg, borderRadius: BorderRadius.md, padding: Spacing.xs, marginBottom: Spacing.lg },
  tab: { flex: 1, paddingVertical: Spacing.sm, alignItems: 'center', position: 'relative' },
  activeTab: {},
  tabText: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontWeight: Typography.fontWeight.medium, fontFamily: Typography.fontFamily.medium },
  activeTabText: { color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.semibold },
  tabIndicator: { position: 'absolute', bottom: 0, left: 16, right: 16, height: 3, backgroundColor: Colors.primary, borderRadius: BorderRadius.round },
  section: { paddingHorizontal: Spacing.lg, marginBottom: Spacing.lg },
  roundCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginBottom: Spacing.md, alignItems: 'center' },
  roundLabel: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: 4 },
  roundNumber: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.primary, fontFamily: Typography.fontFamily.bold, marginBottom: 4 },
  deadline: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: Spacing.md },
  potAmount: { fontSize: Typography.fontSize.xl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: 4 },
  potLabel: { fontSize: Typography.fontSize.sm, color: Colors.textTertiary, fontFamily: Typography.fontFamily.regular },
  contributionProgress: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginBottom: Spacing.md },
  progressLabel: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.semibold, color: Colors.text, fontFamily: Typography.fontFamily.semibold, marginBottom: 4 },
  progressText: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, marginBottom: Spacing.sm, fontFamily: Typography.fontFamily.regular },
  actionButton: { marginBottom: Spacing.sm },
  cycleButton: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: Spacing.sm, padding: Spacing.md, backgroundColor: Colors.surface, borderRadius: BorderRadius.md, borderWidth: 1, borderColor: Colors.border, marginTop: Spacing.sm },
  cycleButtonText: { color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.medium },
  potCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginBottom: Spacing.md, alignItems: 'center' },
  potExpected: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginTop: 4 },
  contributionsList: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md },
  contributionRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: Spacing.md, borderBottomWidth: 1, borderBottomColor: Colors.border },
  contributionInfo: { flex: 1, marginLeft: Spacing.md },
  contributionName: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  contributionAmount: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  votingInfo: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, marginBottom: Spacing.md, fontFamily: Typography.fontFamily.regular },
});
