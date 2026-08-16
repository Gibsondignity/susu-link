import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime, generateTransactionRef } from '../../utils/helpers';

export default function ReceiptScreen() {
  const router = useRouter();
  const { amount, method, transactionRef } = useLocalSearchParams<{ amount: string; method: string; transactionRef: string }>();

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Receipt" showBack onBack={() => router.back()} />
      <View style={styles.receiptCard}>
        <View style={styles.receiptHeader}>
          <Text style={styles.receiptTitle}>SusuLink</Text>
          <Text style={styles.receiptSubtitle}>Official Receipt</Text>
        </View>

        <View style={styles.receiptBody}>
          <View style={styles.receiptRow}>
            <Text style={styles.receiptLabel}>Transaction Ref</Text>
            <Text style={styles.receiptValue}>{transactionRef || 'N/A'}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.receiptRow}>
            <Text style={styles.receiptLabel}>Type</Text>
            <Text style={styles.receiptValue}>Contribution</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.receiptRow}>
            <Text style={styles.receiptLabel}>Method</Text>
            <Text style={styles.receiptValue}>{method || 'N/A'}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.receiptRow}>
            <Text style={styles.receiptLabel}>Amount</Text>
            <AmountDisplay amount={parseFloat(amount || '0')} size="lg" />
          </View>
          <View style={styles.divider} />
          <View style={styles.receiptRow}>
            <Text style={styles.receiptLabel}>Date</Text>
            <Text style={styles.receiptValue}>{formatDateTime(new Date().toISOString())}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.receiptRow}>
            <Text style={styles.receiptLabel}>Status</Text>
            <StatusBadge label="Successful" type="success" />
          </View>
        </View>

        <Text style={styles.receiptFooter}>Thank you for using SusuLink</Text>
      </View>

      <PrimaryButton title="Share Receipt" onPress={() => {}} style={styles.shareButton} />
      <SecondaryButton title="Back to Home" onPress={() => router.replace('/(tabs)/home')} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  receiptCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.xl, marginHorizontal: Spacing.lg, ...Shadows.md, marginBottom: Spacing.xl },
  receiptHeader: { alignItems: 'center', marginBottom: Spacing.xl },
  receiptTitle: { fontSize: Typography.fontSize.xxxl, fontWeight: Typography.fontWeight.bold, color: Colors.primary, fontFamily: Typography.fontFamily.bold },
  receiptSubtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  receiptBody: { marginBottom: Spacing.lg },
  receiptRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: Spacing.md },
  receiptLabel: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  receiptValue: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  divider: { height: 1, backgroundColor: Colors.border },
  receiptFooter: { textAlign: 'center', fontSize: Typography.fontSize.sm, color: Colors.textTertiary, fontFamily: Typography.fontFamily.regular },
  shareButton: { marginHorizontal: Spacing.lg, marginBottom: Spacing.md },
});
