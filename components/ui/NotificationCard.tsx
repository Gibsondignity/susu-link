import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ViewStyle } from 'react-native';
import { Notification } from '../../types';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { formatDateTime } from '../../utils/helpers';

interface NotificationCardProps {
  notification: Notification;
  onPress?: () => void;
  style?: ViewStyle;
}

export const NotificationCard: React.FC<NotificationCardProps> = ({ notification, onPress, style }) => {
  const getTypeColor = () => {
    switch (notification.type) {
      case 'contribution':
        return Colors.primary;
      case 'voting':
        return Colors.info;
      case 'payout':
        return Colors.success;
      case 'room':
        return Colors.secondary;
      case 'verification':
        return Colors.info;
      default:
        return Colors.textSecondary;
    }
  };

  return (
    <TouchableOpacity onPress={onPress} activeOpacity={0.9} style={[styles.card, !notification.read && styles.unread, style]}>
      <View style={[styles.indicator, { backgroundColor: getTypeColor() }]} />
      <View style={styles.content}>
        <Text style={styles.title} numberOfLines={1}>{notification.title}</Text>
        <Text style={styles.message} numberOfLines={2}>{notification.message}</Text>
        <Text style={styles.date}>{formatDateTime(notification.date)}</Text>
      </View>
      {!notification.read && <View style={styles.unreadDot} />}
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
  unread: {
    borderLeftWidth: 3,
    borderLeftColor: Colors.primary,
  },
  indicator: {
    width: 4,
    height: 40,
    borderRadius: BorderRadius.sm,
    marginRight: Spacing.md,
  },
  content: {
    flex: 1,
  },
  title: {
    fontSize: Typography.fontSize.md,
    fontWeight: Typography.fontWeight.semibold,
    color: Colors.text,
    fontFamily: Typography.fontFamily.semibold,
    marginBottom: Spacing.xs,
  },
  message: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    fontFamily: Typography.fontFamily.regular,
    marginBottom: Spacing.xs,
  },
  date: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textTertiary,
    fontFamily: Typography.fontFamily.regular,
  },
  unreadDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: Colors.primary,
    marginLeft: Spacing.sm,
  },
});
