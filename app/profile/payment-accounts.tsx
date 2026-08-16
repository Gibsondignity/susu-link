import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime, generateTransactionRef } from '../../utils/helpers';

export default function PaymentAccountsScreen() {
  const router = useRouter();
  const { user } = useAuth();

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Payment Accounts" showBack onBack={() => router.back()} />
      {user?.payoutAccount ? (
        <View style={styles.accountCard}>
          <View style={styles.accountHeader}>
            <View style={styles.providerIcon}>
              <Ionicons name="card" size={24} color={Colors.primary} />
            </View>
            <View style={styles.accountInfo}>
              <Text style={styles.providerName}>{user.payoutAccount.provider}</Text>
              <Text style={styles.accountName}>{user.payoutAccount.name}</Text>
              <Text style={styles.accountNumber}>{user.payoutAccount.number}</Text>
            </View>
            <StatusBadge label="Verified" type="success" />
          </View>
        </View>
      ) : (
        <EmptyState
          title="No payment account"
          description="Add a payment account to receive payouts."
          actionLabel="Add Payment Account"
          onAction={() => {}}
        />
      )}

      <PrimaryButton title="Add Payment Account" onPress={() => {}} style={styles.addButton} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  accountCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, marginHorizontal: Spacing.lg, ...Shadows.md, marginBottom: Spacing.xl },
  accountHeader: { flexDirection: 'row', alignItems: 'center' },
  providerIcon: { width: 48, height: 48, borderRadius: BorderRadius.md, backgroundColor: Colors.primary + '15', alignItems: 'center', justifyContent: 'center', marginRight: Spacing.md },
  accountInfo: { flex: 1 },
  providerName: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.semibold, color: Colors.text, fontFamily: Typography.fontFamily.semibold, marginBottom: 2 },
  accountName: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  accountNumber: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  addButton: { marginHorizontal: Spacing.lg },
});
