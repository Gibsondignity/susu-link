import React from 'react';
import { View, Text, StyleSheet, ViewStyle } from 'react-native';
import { Transaction } from '../../types';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { formatCurrency, formatDateTime } from '../../utils/helpers';

interface TransactionCardProps {
  transaction: Transaction;
  style?: ViewStyle;
}

export const TransactionCard: React.FC<TransactionCardProps> = ({ transaction, style }) => {
  const getIcon = () => {
    switch (transaction.type) {
      case 'contribution':
        return { symbol: '-', color: Colors.error };
      case 'payout':
        return { symbol: '+', color: Colors.success };
      case 'vote':
        return { symbol: 'V', color: Colors.info };
      default:
        return { symbol: '•', color: Colors.textSecondary };
    }
  };

  const icon = getIcon();

  return (
    <View style={[styles.card, style]}>
      <View style={styles.left}>
        <View style={[styles.iconContainer, { backgroundColor: icon.color + '20' }]}>
          <Text style={[styles.icon, { color: icon.color }]}>{icon.symbol}</Text>
        </View>
        <View style={styles.info}>
          <Text style={styles.description} numberOfLines={1}>{transaction.description}</Text>
          <Text style={styles.roomName}>{transaction.roomName}</Text>
          <Text style={styles.date}>{formatDateTime(transaction.date)}</Text>
        </View>
      </View>
      <View style={styles.right}>
        <Text style={[styles.amount, { color: transaction.type === 'payout' ? Colors.success : Colors.text }]}>
          {transaction.type === 'payout' ? '+' : transaction.type === 'contribution' ? '-' : ''}{formatCurrency(transaction.amount, transaction.currency)}
        </Text>
        <View style={[styles.statusBadge, { backgroundColor: transaction.status === 'success' ? Colors.successLight : transaction.status === 'pending' ? Colors.warningLight : Colors.errorLight }]}>
          <Text style={[styles.statusText, { color: transaction.status === 'success' ? Colors.success : transaction.status === 'pending' ? Colors.warning : Colors.error }]}>
            {transaction.status.charAt(0).toUpperCase() + transaction.status.slice(1)}
          </Text>
        </View>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: Colors.surface,
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    marginBottom: Spacing.sm,
    ...Shadows.sm,
  },
  left: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  iconContainer: {
    width: 40,
    height: 40,
    borderRadius: BorderRadius.md,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: Spacing.md,
  },
  icon: {
    fontSize: Typography.fontSize.lg,
    fontWeight: Typography.fontWeight.bold,
    fontFamily: Typography.fontFamily.bold,
  },
  info: {
    flex: 1,
  },
  description: {
    fontSize: Typography.fontSize.md,
    fontWeight: Typography.fontWeight.medium,
    color: Colors.text,
    fontFamily: Typography.fontFamily.medium,
  },
  roomName: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    marginTop: 2,
    fontFamily: Typography.fontFamily.regular,
  },
  date: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textTertiary,
    marginTop: 2,
    fontFamily: Typography.fontFamily.regular,
  },
  right: {
    alignItems: 'flex-end',
  },
  amount: {
    fontSize: Typography.fontSize.md,
    fontWeight: Typography.fontWeight.bold,
    fontFamily: Typography.fontFamily.bold,
  },
  statusBadge: {
    marginTop: Spacing.xs,
    paddingHorizontal: Spacing.sm,
    paddingVertical: Spacing.xs,
    borderRadius: BorderRadius.sm,
  },
  statusText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: Typography.fontWeight.semibold,
    fontFamily: Typography.fontFamily.medium,
  },
});
