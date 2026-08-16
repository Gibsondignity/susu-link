import React from 'react';
import { View, Text, StyleSheet, ViewStyle } from 'react-native';
import { Contribution } from '../../types';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { formatCurrency } from '../../utils/helpers';
import { StatusBadge } from './StatusBadge';
import { Avatar } from './Avatar';

interface ContributionRowProps {
  contribution: Contribution;
  style?: ViewStyle;
}

export const ContributionRow: React.FC<ContributionRowProps> = ({ contribution, style }) => {
  return (
    <View style={[styles.row, style]}>
      <View style={styles.left}>
        <Avatar name={contribution.memberName} size={36} />
        <View style={styles.info}>
          <Text style={styles.name} numberOfLines={1}>{contribution.memberName}</Text>
          <Text style={styles.round}>Round {contribution.round}</Text>
        </View>
      </View>
      <View style={styles.right}>
        <Text style={styles.amount}>{formatCurrency(contribution.amount)}</Text>
        <StatusBadge
          label={contribution.status === 'paid' ? 'Paid' : contribution.status === 'late' ? 'Late' : 'Pending'}
          type={contribution.status === 'paid' ? 'success' : contribution.status === 'late' ? 'error' : 'pending'}
        />
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: Spacing.md,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
  },
  left: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  info: {
    marginLeft: Spacing.md,
    flex: 1,
  },
  name: {
    fontSize: Typography.fontSize.md,
    fontWeight: Typography.fontWeight.medium,
    color: Colors.text,
    fontFamily: Typography.fontFamily.medium,
  },
  round: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    fontFamily: Typography.fontFamily.regular,
  },
  right: {
    alignItems: 'flex-end',
  },
  amount: {
    fontSize: Typography.fontSize.md,
    fontWeight: Typography.fontWeight.bold,
    color: Colors.text,
    fontFamily: Typography.fontFamily.bold,
    marginBottom: Spacing.xs,
  },
});
