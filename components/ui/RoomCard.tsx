import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ViewStyle } from 'react-native';
import { Room } from '../../types';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { Avatar } from './Avatar';
import { StatusBadge } from './StatusBadge';
import { formatCurrency, formatDate } from '../../utils/helpers';

interface RoomCardProps {
  room: Room;
  onPress: () => void;
  style?: ViewStyle;
}

export const RoomCard: React.FC<RoomCardProps> = ({ room, onPress, style }) => {
  return (
    <TouchableOpacity onPress={onPress} activeOpacity={0.9} style={[styles.card, style]}>
      <View style={styles.header}>
        <View style={styles.titleRow}>
          <Text style={styles.name} numberOfLines={1}>{room.name}</Text>
          <StatusBadge label={room.status === 'active' ? 'Active' : room.status === 'forming' ? 'Forming' : 'Completed'} type={room.status === 'active' ? 'success' : room.status === 'forming' ? 'info' : 'pending'} />
        </View>
        <Text style={styles.code}>{room.code}</Text>
      </View>
      <View style={styles.details}>
        <View style={styles.detailItem}>
          <Text style={styles.detailLabel}>Frequency</Text>
          <Text style={styles.detailValue}>{room.frequency === 'daily' ? 'Daily' : 'Weekly'}{room.contributionDay ? ` · ${room.contributionDay}` : ''}</Text>
        </View>
        <View style={styles.detailItem}>
          <Text style={styles.detailLabel}>Contribution</Text>
          <Text style={styles.detailValue}>{formatCurrency(room.contributionAmount)}</Text>
        </View>
        <View style={styles.detailItem}>
          <Text style={styles.detailLabel}>Members</Text>
          <Text style={styles.detailValue}>{room.members.length} / {room.maxMembers}</Text>
        </View>
      </View>
      <View style={styles.footer}>
        <View>
          <Text style={styles.footerLabel}>Current Pot</Text>
          <Text style={styles.potAmount}>{formatCurrency(room.currentPot)}</Text>
        </View>
        {room.status === 'active' && (
          <View style={styles.roundInfo}>
            <Text style={styles.roundText}>Round {room.currentRound} of {room.totalRounds}</Text>
            <View style={styles.progressContainer}>
              <View style={styles.progressBar}>
                <View style={[styles.progressFill, { width: room.totalRounds > 0 ? `${(room.currentRound / room.totalRounds) * 100}%` : '0%' }]} />
              </View>
            </View>
          </View>
        )}
      </View>
    </TouchableOpacity>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: Colors.surface,
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
    marginBottom: Spacing.md,
    ...Shadows.md,
  },
  header: {
    marginBottom: Spacing.md,
  },
  titleRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.xs,
  },
  name: {
    fontSize: Typography.fontSize.lg,
    fontWeight: Typography.fontWeight.bold,
    color: Colors.text,
    fontFamily: Typography.fontFamily.bold,
    flex: 1,
    marginRight: Spacing.sm,
  },
  code: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    fontFamily: Typography.fontFamily.regular,
  },
  details: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: Spacing.md,
    paddingBottom: Spacing.md,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
  },
  detailItem: {
    flex: 1,
  },
  detailLabel: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textTertiary,
    marginBottom: Spacing.xs,
    fontFamily: Typography.fontFamily.regular,
    textTransform: 'uppercase',
  },
  detailValue: {
    fontSize: Typography.fontSize.sm,
    color: Colors.text,
    fontWeight: Typography.fontWeight.medium,
    fontFamily: Typography.fontFamily.medium,
  },
  footer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  footerLabel: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textTertiary,
    marginBottom: Spacing.xs,
    fontFamily: Typography.fontFamily.regular,
  },
  potAmount: {
    fontSize: Typography.fontSize.xl,
    fontWeight: Typography.fontWeight.bold,
    color: Colors.primary,
    fontFamily: Typography.fontFamily.bold,
  },
  roundInfo: {
    alignItems: 'flex-end',
  },
  roundText: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    marginBottom: Spacing.xs,
    fontFamily: Typography.fontFamily.medium,
  },
  progressContainer: {
    width: 100,
  },
  progressBar: {
    height: 6,
    backgroundColor: Colors.border,
    borderRadius: BorderRadius.round,
    overflow: 'hidden',
  },
  progressFill: {
    height: '100%',
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.round,
  },
});
