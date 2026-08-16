import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime, generateTransactionRef } from '../../utils/helpers';

export default function VerificationScreen() {
  const router = useRouter();
  const { user, updateUser } = useAuth();
  const [isVerifying, setIsVerifying] = useState(false);
  const [verified, setVerified] = useState(user?.isVerified);

  const handleVerify = async () => {
    setIsVerifying(true);
    await new Promise((resolve) => setTimeout(resolve, 2000));
    setVerified(true);
    updateUser({ isVerified: true, verification: { ...user!.verification, identity: true } });
    setIsVerifying(false);
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Verification" showBack onBack={() => router.back()} />
      <View style={styles.verificationSection}>
        <View style={[styles.verificationCard, verified && styles.verifiedCard]}>
          <View style={styles.verificationHeader}>
            <Ionicons name={verified ? 'checkmark-circle' : 'time'} size={40} color={verified ? Colors.success : Colors.warning} />
            <Text style={[styles.verificationTitle, verified && styles.verifiedTitle]}>
              {verified ? 'Identity Verified' : 'Verification Pending'}
            </Text>
            <Text style={styles.verificationMessage}>
              {verified ? 'Your identity has been successfully verified.' : 'Complete verification to unlock all features.'}
            </Text>
          </View>
        </View>

        <View style={styles.verificationSteps}>
          <View style={[styles.step, verified && styles.stepCompleted]}>
            <View style={[styles.stepCircle, verified && styles.stepCircleCompleted]}>
              {verified ? <Ionicons name="checkmark" size={20} color={Colors.white} /> : <Text style={styles.stepNumber}>1</Text>}
            </View>
            <View style={styles.stepInfo}>
              <Text style={styles.stepLabel}>Personal Details</Text>
              <Text style={styles.stepStatus}>{verified ? 'Completed' : 'In Progress'}</Text>
            </View>
          </View>
          <View style={[styles.step, verified && styles.stepCompleted]}>
            <View style={[styles.stepCircle, verified && styles.stepCircleCompleted]}>
              {verified ? <Ionicons name="checkmark" size={20} color={Colors.white} /> : <Text style={styles.stepNumber}>2</Text>}
            </View>
            <View style={styles.stepInfo}>
              <Text style={styles.stepLabel}>Ghana Card Identity</Text>
              <Text style={styles.stepStatus}>{verified ? 'Completed' : 'Pending'}</Text>
            </View>
          </View>
          <View style={styles.step}>
            <View style={styles.stepCircle}>
              <Text style={styles.stepNumber}>3</Text>
            </View>
            <View style={styles.stepInfo}>
              <Text style={styles.stepLabel}>Phone Verification</Text>
              <Text style={styles.stepStatus}>{user?.verification.phone ? 'Verified' : 'Pending'}</Text>
            </View>
          </View>
          <View style={styles.step}>
            <View style={styles.stepCircle}>
              <Text style={styles.stepNumber}>4</Text>
            </View>
            <View style={styles.stepInfo}>
              <Text style={styles.stepLabel}>Payout Account</Text>
              <Text style={styles.stepStatus}>{user?.verification.payoutAccount ? 'Verified' : 'Pending'}</Text>
            </View>
          </View>
        </View>

        {!verified && (
          <PrimaryButton title="Verify Now" onPress={handleVerify} loading={isVerifying} style={styles.verifyButton} />
        )}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  verificationSection: { padding: Spacing.lg },
  verificationCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.xl, ...Shadows.md, alignItems: 'center', marginBottom: Spacing.xl },
  verifiedCard: { backgroundColor: Colors.successLight, borderWidth: 2, borderColor: Colors.success },
  verificationHeader: { alignItems: 'center' },
  verificationTitle: { fontSize: Typography.fontSize.xl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginTop: Spacing.md, marginBottom: Spacing.sm },
  verifiedTitle: { color: Colors.success },
  verificationMessage: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, textAlign: 'center', fontFamily: Typography.fontFamily.regular },
  verificationSteps: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginBottom: Spacing.xl },
  step: { flexDirection: 'row', alignItems: 'center', paddingVertical: Spacing.md },
  stepCompleted: { opacity: 0.7 },
  stepCircle: { width: 32, height: 32, borderRadius: 16, backgroundColor: Colors.border, alignItems: 'center', justifyContent: 'center', marginRight: Spacing.md },
  stepCircleCompleted: { backgroundColor: Colors.success },
  stepNumber: { fontSize: Typography.fontSize.sm, fontWeight: Typography.fontWeight.bold, color: Colors.textSecondary, fontFamily: Typography.fontFamily.bold },
  stepInfo: { flex: 1 },
  stepLabel: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.medium, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  stepStatus: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  verifyButton: { marginTop: Spacing.lg },
});
