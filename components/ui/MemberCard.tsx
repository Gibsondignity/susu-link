import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ViewStyle } from 'react-native';
import { Member } from '../../types';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { Avatar } from './Avatar';
import { StatusBadge } from './StatusBadge';
import { VerificationBadge } from './VerificationBadge';

interface MemberCardProps {
  member: Member;
  onPress?: () => void;
  showRole?: boolean;
  style?: ViewStyle;
}

export const MemberCard: React.FC<MemberCardProps> = ({ member, onPress, showRole = true, style }) => {
  const getStatus = (): { label: string; type: 'success' | 'warning' | 'info' | 'error' } | null => {
    if (member.hasReceived) return { label: 'Received', type: 'info' };
    if (member.hasPaid) return { label: 'Paid', type: 'success' };
    if (member.isEligible) return { label: 'Eligible', type: 'success' };
    return { label: 'Pending', type: 'warning' };
  };

  const status = getStatus();

  return (
    <TouchableOpacity onPress={onPress} activeOpacity={0.9} style={[styles.card, style]}>
      <Avatar name={member.name} uri={member.avatar} size={44} />
      <View style={styles.info}>
        <View style={styles.nameRow}>
          <Text style={styles.name} numberOfLines={1}>{member.name}</Text>
          {showRole && member.role === 'admin' && (
            <View style={styles.adminBadge}>
              <Text style={styles.adminText}>Admin</Text>
            </View>
          )}
        </View>
        <View style={styles.statusRow}>
          <VerificationBadge verified={member.isVerified} />
          {status && <StatusBadge label={status.label} type={status.type} />}
        </View>
      </View>
    </TouchableOpacity>
  );
};

const styles = StyleSheet.create({
  card: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.surface,
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    marginBottom: Spacing.sm,
    ...Shadows.sm,
  },
  info: {
    flex: 1,
    marginLeft: Spacing.md,
  },
  nameRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: Spacing.xs,
  },
  name: {
    fontSize: Typography.fontSize.md,
    fontWeight: Typography.fontWeight.semibold,
    color: Colors.text,
    fontFamily: Typography.fontFamily.semibold,
    flex: 1,
    marginRight: Spacing.sm,
  },
  adminBadge: {
    backgroundColor: Colors.secondaryLight,
    paddingHorizontal: Spacing.sm,
    paddingVertical: Spacing.xs,
    borderRadius: BorderRadius.sm,
  },
  adminText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: Typography.fontWeight.semibold,
    color: Colors.secondaryDark,
    fontFamily: Typography.fontFamily.medium,
  },
  statusRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
  },
});
