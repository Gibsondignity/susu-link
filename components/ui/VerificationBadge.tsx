import React from 'react';
import { View, Text, StyleSheet, ViewStyle } from 'react-native';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

interface VerificationBadgeProps {
  verified: boolean;
  label?: string;
  style?: ViewStyle;
}

export const VerificationBadge: React.FC<VerificationBadgeProps> = ({ verified, label, style }) => {
  return (
    <View style={[styles.container, style]}>
      <View style={[styles.badge, { backgroundColor: verified ? Colors.successLight : Colors.warningLight }]}>
        <Text style={[styles.text, { color: verified ? Colors.success : Colors.warning }]}>
          {verified ? 'Verified' : 'Unverified'}
        </Text>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  badge: {
    paddingHorizontal: Spacing.sm,
    paddingVertical: Spacing.xs,
    borderRadius: BorderRadius.sm,
  },
  text: {
    fontSize: Typography.fontSize.xs,
    fontWeight: Typography.fontWeight.semibold,
    fontFamily: Typography.fontFamily.medium,
  },
});
