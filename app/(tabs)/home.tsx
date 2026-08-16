import React from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, RoomCard, Avatar, StatusBadge, EmptyState } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency } from '../../utils/helpers';

export default function HomeScreen() {
  const router = useRouter();
  const { user } = useAuth();
  const { rooms } = useRooms();
  const activeRooms = rooms.filter((r) => r.status === 'active');

  const getGreeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return 'Good morning';
    if (hour < 17) return 'Good afternoon';
    return 'Good evening';
  };

  const totalContributions = activeRooms.reduce((sum, room) => {
    return sum + room.members.filter((m) => m.userId === user?.id && m.hasPaid).length * room.contributionAmount;
  }, 0);

  const nextDue = activeRooms.length > 0 ? activeRooms[0].contributionDay || 'Today' : 'No upcoming';

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <View style={styles.header}>
        <View style={styles.greetingRow}>
          <View>
            <Text style={styles.greeting}>{getGreeting()}, {user?.firstName}</Text>
            <Text style={styles.subGreeting}>Here's your susu overview</Text>
          </View>
          <TouchableOpacity onPress={() => router.push('/(tabs)/notifications')} style={styles.notificationButton}>
            <Ionicons name="notifications" size={24} color={Colors.text} />
            <View style={styles.notificationDot} />
          </TouchableOpacity>
        </View>
      </View>

      <View style={styles.summaryCard}>
        <Text style={styles.summaryTitle}>Your Susu Overview</Text>
        <View style={styles.summaryGrid}>
          <View style={styles.summaryItem}>
            <Text style={styles.summaryValue}>{activeRooms.length}</Text>
            <Text style={styles.summaryLabel}>Active Rooms</Text>
          </View>
          <View style={styles.summaryItem}>
            <Text style={styles.summaryValue}>{formatCurrency(totalContributions)}</Text>
            <Text style={styles.summaryLabel}>Total Contributions</Text>
          </View>
          <View style={styles.summaryItem}>
            <Text style={styles.summaryValue}>{formatCurrency(activeRooms[0]?.contributionAmount || 0)}</Text>
            <Text style={styles.summaryLabel}>Upcoming Contribution</Text>
          </View>
          <View style={styles.summaryItem}>
            <Text style={styles.summaryValue}>{nextDue}</Text>
            <Text style={styles.summaryLabel}>Next Due</Text>
          </View>
        </View>
        <PrimaryButton title="Make Contribution" onPress={() => {}} style={styles.contributeButton} />
      </View>

      <View style={styles.quickActions}>
        <TouchableOpacity style={styles.quickAction} onPress={() => router.push('/room/create')}>
          <View style={[styles.quickActionIcon, { backgroundColor: Colors.primary + '15' }]}>
            <Ionicons name="add-circle" size={24} color={Colors.primary} />
          </View>
          <Text style={styles.quickActionText}>Create Room</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.quickAction} onPress={() => router.push('/room/join')}>
          <View style={[styles.quickActionIcon, { backgroundColor: Colors.secondary + '15' }]}>
            <Ionicons name="enter" size={24} color={Colors.secondary} />
          </View>
          <Text style={styles.quickActionText}>Join Room</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.quickAction} onPress={() => {}}>
          <View style={[styles.quickActionIcon, { backgroundColor: Colors.success + '15' }]}>
            <Ionicons name="card" size={24} color={Colors.success} />
          </View>
          <Text style={styles.quickActionText}>Pay Contribution</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.quickAction} onPress={() => {}}>
          <View style={[styles.quickActionIcon, { backgroundColor: Colors.info + '15' }]}>
            <Ionicons name="people" size={24} color={Colors.info} />
          </View>
          <Text style={styles.quickActionText}>Invite Member</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Active Rooms</Text>
        {activeRooms.length === 0 ? (
          <EmptyState
            title="No active rooms"
            description="Create or join a susu room to get started."
            actionLabel="Create Room"
            onAction={() => router.push('/room/create')}
            secondaryActionLabel="Join Room"
            onSecondaryAction={() => router.push('/room/join')}
          />
        ) : (
          activeRooms.map((room) => (
            <RoomCard
              key={room.id}
              room={room}
              onPress={() => router.push(`/room/${room.id}`)}
            />
          ))
        )}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.lg, paddingBottom: Spacing.xxl },
  header: { marginBottom: Spacing.lg },
  greetingRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  greeting: { fontSize: Typography.fontSize.xl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold },
  subGreeting: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginTop: 4 },
  notificationButton: { position: 'relative' },
  notificationDot: { position: 'absolute', top: 4, right: 4, width: 8, height: 8, borderRadius: 4, backgroundColor: Colors.error },
  summaryCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, marginBottom: Spacing.lg, ...Shadows.md },
  summaryTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.lg },
  summaryGrid: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: Spacing.lg },
  summaryItem: { width: '50%', marginBottom: Spacing.md },
  summaryValue: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.primary, fontFamily: Typography.fontFamily.bold, marginBottom: 4 },
  summaryLabel: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  contributeButton: { marginTop: Spacing.sm },
  quickActions: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: Spacing.xl },
  quickAction: { alignItems: 'center', flex: 1 },
  quickActionIcon: { width: 48, height: 48, borderRadius: BorderRadius.md, alignItems: 'center', justifyContent: 'center', marginBottom: Spacing.sm },
  quickActionText: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, textAlign: 'center', fontFamily: Typography.fontFamily.regular },
  section: { marginBottom: Spacing.xl },
  sectionTitle: { fontSize: Typography.fontSize.xl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.md },
});
