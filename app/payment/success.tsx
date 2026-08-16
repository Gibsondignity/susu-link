import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime, generateTransactionRef } from '../../utils/helpers';

export default function PaymentSuccessScreen() {
  const router = useRouter();
  const { amount, method, transactionRef } = useLocalSearchParams<{ amount: string; method: string; transactionRef: string }>();

  return (
    <View style={styles.container}>
      <View style={styles.content}>
        <View style={styles.iconContainer}>
          <Ionicons name="checkmark-circle" size={80} color={Colors.success} />
        </View>
        <Text style={styles.title}>Contribution Successful</Text>
        <Text style={styles.subtitle}>Your contribution has been processed.</Text>

        <View style={styles.detailsCard}>
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>Amount</Text>
            <AmountDisplay amount={parseFloat(amount || '0')} size="lg" />
          </View>
          <View style={styles.divider} />
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>Method</Text>
            <Text style={styles.detailValue}>{method}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>Transaction Ref</Text>
            <Text style={styles.detailValue}>{transactionRef}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>Date</Text>
            <Text style={styles.detailValue}>{formatDateTime(new Date().toISOString())}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>Status</Text>
            <StatusBadge label="Successful" type="success" />
          </View>
        </View>

        <View style={styles.actions}>
          <PrimaryButton title="View Room" onPress={() => router.back()} />
          <SecondaryButton title="View Receipt" onPress={() => router.push('/payment/receipt')} />
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background, justifyContent: 'center' },
  content: { padding: Spacing.xxl, alignItems: 'center' },
  iconContainer: { marginBottom: Spacing.lg },
  title: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.sm, textAlign: 'center' },
  subtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: Spacing.xxl, textAlign: 'center' },
  detailsCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, width: '100%', ...Shadows.md, marginBottom: Spacing.xxl },
  detailRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: Spacing.md },
  detailLabel: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  detailValue: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  divider: { height: 1, backgroundColor: Colors.border },
  actions: { width: '100%', gap: Spacing.md },
});
