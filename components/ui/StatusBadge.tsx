import React from 'react';
import { View, Text, StyleSheet, ViewStyle } from 'react-native';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

type StatusType = 'success' | 'warning' | 'error' | 'info' | 'pending' | 'paid' | 'active' | 'eligible' | 'received' | 'late';

interface StatusBadgeProps {
  label: string;
  type?: StatusType;
  style?: ViewStyle;
}

const typeColors: Record<StatusType, { bg: string; text: string }> = {
  success: { bg: Colors.successLight, text: Colors.success },
  warning: { bg: Colors.warningLight, text: Colors.warning },
  error: { bg: Colors.errorLight, text: Colors.error },
  info: { bg: Colors.infoLight, text: Colors.info },
  pending: { bg: Colors.warningLight, text: Colors.warning },
  paid: { bg: Colors.successLight, text: Colors.success },
  active: { bg: Colors.infoLight, text: Colors.info },
  eligible: { bg: Colors.successLight, text: Colors.success },
  received: { bg: Colors.infoLight, text: Colors.info },
  late: { bg: Colors.errorLight, text: Colors.error },
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, type = 'info', style }) => {
  const colors = typeColors[type];
  return (
    <View style={[styles.badge, { backgroundColor: colors.bg }, style]}>
      <Text style={[styles.text, { color: colors.text }]}>{label}</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  badge: {
    paddingHorizontal: Spacing.sm,
    paddingVertical: Spacing.xs,
    borderRadius: BorderRadius.sm,
    alignSelf: 'flex-start',
  },
  text: {
    fontSize: Typography.fontSize.xs,
    fontWeight: Typography.fontWeight.semibold,
    fontFamily: Typography.fontFamily.medium,
    textTransform: 'uppercase',
  },
});
