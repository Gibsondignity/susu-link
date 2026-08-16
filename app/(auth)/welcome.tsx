import React, { useEffect } from 'react';
import { View, Text, StyleSheet, Image, TouchableOpacity, ScrollView } from 'react-native';
import { useRouter } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton } from '../../components/ui';

export default function WelcomeScreen() {
  const router = useRouter();

  useEffect(() => {
    const timer = setTimeout(() => {
    }, 3000);
    return () => clearTimeout(timer);
  }, []);

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.logoContainer}>
        <View style={styles.logoCircle}>
          <Text style={styles.logoText}>S</Text>
        </View>
        <Text style={styles.logoName}>SusuLink</Text>
        <Text style={styles.tagline}>Save together. Grow together.</Text>
      </View>

      <View style={styles.illustration}>
        <View style={styles.illustrationCard}>
          <Text style={styles.illustrationEmoji}>👥</Text>
          <View style={styles.illustrationRow}>
            <View style={styles.avatarPlaceholder} />
            <View style={styles.avatarPlaceholder} />
            <View style={styles.avatarPlaceholder} />
          </View>
          <View style={styles.illustrationBar}>
            <View style={styles.illustrationBarFill} />
          </View>
          <Text style={styles.illustrationText}>GHS 1,400</Text>
        </View>
      </View>

      <View style={styles.trustIndicators}>
        <View style={styles.trustItem}>
          <Text style={styles.trustIcon}>✓</Text>
          <Text style={styles.trustText}>Verified Members</Text>
        </View>
        <View style={styles.trustItem}>
          <Text style={styles.trustIcon}>✓</Text>
          <Text style={styles.trustText}>Transparent Contributions</Text>
        </View>
        <View style={styles.trustItem}>
          <Text style={styles.trustIcon}>✓</Text>
          <Text style={styles.trustText}>Fair Voting</Text>
        </View>
      </View>

      <View style={styles.actions}>
        <PrimaryButton title="Get Started" onPress={() => router.push('/(auth)/register')} />
        <SecondaryButton title="Sign In" onPress={() => router.push('/(auth)/login')} variant="text" />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  content: {
    flexGrow: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: Spacing.xxl,
    paddingTop: Spacing.xxxl * 2,
  },
  logoContainer: {
    alignItems: 'center',
    marginBottom: Spacing.xxl,
  },
  logoCircle: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: Colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: Spacing.md,
    ...Shadows.lg,
  },
  logoText: {
    fontSize: 36,
    fontWeight: 'bold',
    color: Colors.white,
    fontFamily: Typography.fontFamily.bold,
  },
  logoName: {
    fontSize: Typography.fontSize.xxxl,
    fontWeight: Typography.fontWeight.bold,
    color: Colors.primary,
    fontFamily: Typography.fontFamily.bold,
    marginBottom: Spacing.sm,
  },
  tagline: {
    fontSize: Typography.fontSize.md,
    color: Colors.textSecondary,
    fontFamily: Typography.fontFamily.regular,
  },
  illustration: {
    marginVertical: Spacing.xxl,
    alignItems: 'center',
  },
  illustrationCard: {
    backgroundColor: Colors.surface,
    borderRadius: BorderRadius.xl,
    padding: Spacing.xl,
    width: 260,
    alignItems: 'center',
    ...Shadows.lg,
  },
  illustrationEmoji: {
    fontSize: 48,
    marginBottom: Spacing.md,
  },
  illustrationRow: {
    flexDirection: 'row',
    gap: Spacing.sm,
    marginBottom: Spacing.md,
  },
  avatarPlaceholder: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: Colors.primaryLight,
  },
  illustrationBar: {
    width: '100%',
    height: 8,
    backgroundColor: Colors.border,
    borderRadius: BorderRadius.round,
    overflow: 'hidden',
    marginBottom: Spacing.sm,
  },
  illustrationBarFill: {
    width: '80%',
    height: '100%',
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.round,
  },
  illustrationText: {
    fontSize: Typography.fontSize.lg,
    fontWeight: Typography.fontWeight.bold,
    color: Colors.primary,
    fontFamily: Typography.fontFamily.bold,
  },
  trustIndicators: {
    marginVertical: Spacing.xl,
    gap: Spacing.md,
  },
  trustItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
  },
  trustIcon: {
    color: Colors.success,
    fontSize: Typography.fontSize.md,
    fontWeight: Typography.fontWeight.bold,
  },
  trustText: {
    fontSize: Typography.fontSize.md,
    color: Colors.textSecondary,
    fontFamily: Typography.fontFamily.regular,
  },
  actions: {
    width: '100%',
    gap: Spacing.md,
  },
});
