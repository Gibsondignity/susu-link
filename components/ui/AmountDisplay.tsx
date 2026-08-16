import React from 'react';
import { Text, StyleSheet, TextStyle } from 'react-native';
import { Colors, Typography } from '../../constants/theme';
import { formatCurrency } from '../../utils/helpers';

interface AmountDisplayProps {
  amount: number;
  currency?: string;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  style?: TextStyle;
  showCurrency?: boolean;
}

export const AmountDisplay: React.FC<AmountDisplayProps> = ({ amount, currency = 'GHS', size = 'md', style, showCurrency = true }) => {
  const fontSizeMap = { sm: Typography.fontSize.sm, md: Typography.fontSize.md, lg: Typography.fontSize.lg, xl: Typography.fontSize.xl };
  return (
    <Text style={[styles.text, { fontSize: fontSizeMap[size] }, style]}>
      {showCurrency ? formatCurrency(amount, currency) : amount.toFixed(2)}
    </Text>
  );
};

const styles = StyleSheet.create({
  text: {
    fontWeight: Typography.fontWeight.bold,
    color: Colors.text,
    fontFamily: Typography.fontFamily.bold,
  },
});
