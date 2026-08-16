import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime, generateTransactionRef } from '../../utils/helpers';

export default function SupportScreen() {
  const router = useRouter();

  const supportOptions = [
    { id: 'contribution', label: 'Contribution Issue', icon: 'card', description: 'Problem with contribution payment' },
    { id: 'payout', label: 'Payout Issue', icon: 'cash', description: 'Issue receiving payout' },
    { id: 'member', label: 'Report Member', icon: 'person', description: 'Report inappropriate behaviour' },
    { id: 'verification', label: 'Account Verification', icon: 'shield-checkmark', description: 'Problem with identity verification' },
    { id: 'room', label: 'Room Dispute', icon: 'people', description: 'Dispute within a susu room' },
    { id: 'contact', label: 'Contact Support', icon: 'chatbubbles', description: 'Speak to our support team' },
  ];

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Help & Support" showBack onBack={() => router.back()} />
      <Text style={styles.subtitle}>How can we help you today?</Text>

      <View style={styles.optionsList}>
        {supportOptions.map((option) => (
          <TouchableOpacity key={option.id} style={styles.optionCard} onPress={() => router.push(`/profile/dispute?category=${option.id}`)}>
            <View style={styles.optionIcon}>
              <Ionicons name={option.icon as any} size={22} color={Colors.primary} />
            </View>
            <View style={styles.optionInfo}>
              <Text style={styles.optionLabel}>{option.label}</Text>
              <Text style={styles.optionDescription}>{option.description}</Text>
            </View>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
        ))}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  subtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, paddingHorizontal: Spacing.lg, marginBottom: Spacing.xl },
  optionsList: { paddingHorizontal: Spacing.lg },
  optionCard: { flexDirection: 'row', alignItems: 'center', backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.sm, marginBottom: Spacing.md },
  optionIcon: { width: 40, height: 40, borderRadius: BorderRadius.md, backgroundColor: Colors.primary + '15', alignItems: 'center', justifyContent: 'center', marginRight: Spacing.md },
  optionInfo: { flex: 1 },
  optionLabel: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium, marginBottom: 2 },
  optionDescription: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
});
