import React from 'react';
import { View, StyleSheet, ViewStyle } from 'react-native';
import { Colors, Spacing, BorderRadius } from '../../constants/theme';

interface ProgressBarProps {
  progress: number;
  total: number;
  style?: ViewStyle;
  height?: number;
}

export const ProgressBar: React.FC<ProgressBarProps> = ({ progress, total, style, height = 8 }) => {
  const percentage = total > 0 ? Math.min((progress / total) * 100, 100) : 0;
  return (
    <View style={[styles.container, style]}>
      <View style={[styles.track, { height }]}>
        <View style={[styles.fill, { width: `${percentage}%`, height }]} />
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    width: '100%',
  },
  track: {
    backgroundColor: Colors.border,
    borderRadius: BorderRadius.round,
    overflow: 'hidden',
  },
  fill: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.round,
  },
});
