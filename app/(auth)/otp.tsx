import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { PrimaryButton, SecondaryButton } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { DEFAULT_COUNTRY_CODE } from '../../constants';

export default function OtpScreen() {
  const router = useRouter();
  const { phone } = useLocalSearchParams<{ phone?: string }>();
  const { verifyOtp, isLoading, user } = useAuth();
  const [otp, setOtp] = useState(['', '', '', '', '', '']);
  const [resendCooldown, setResendCooldown] = useState(0);
  const [error, setError] = useState('');

  useEffect(() => {
    if (resendCooldown > 0) {
      const timer = setTimeout(() => setResendCooldown(resendCooldown - 1), 1000);
      return () => clearTimeout(timer);
    }
  }, [resendCooldown]);

  const handleVerify = async () => {
    const code = otp.join('');
    if (code.length !== 6) {
      setError('Please enter the 6-digit code');
      return;
    }
    const success = await verifyOtp(code);
    if (success) {
      if (user?.isVerified) {
        router.replace('/(tabs)/home');
      } else {
        router.replace('/(auth)/verify-identity');
      }
    } else {
      setError('Invalid verification code');
    }
  };

  const handleResend = () => {
    setResendCooldown(30);
    setOtp(['', '', '', '', '', '']);
    setError('');
  };

  const displayPhone = phone || (user?.phone || DEFAULT_COUNTRY_CODE + ' XX XXX XXXX');

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
        <Ionicons name="arrow-back" size={24} color={Colors.text} />
      </TouchableOpacity>

      <View style={styles.header}>
        <View style={styles.iconContainer}>
          <Ionicons name="shield-checkmark" size={48} color={Colors.primary} />
        </View>
        <Text style={styles.title}>Verify Your Number</Text>
        <Text style={styles.subtitle}>We sent a verification code to {displayPhone}</Text>
      </View>

      <View style={styles.otpContainer}>
        {otp.map((digit, index) => (
          <View
            key={index}
            style={[styles.otpBox, digit && styles.otpBoxFilled]}
          >
            <Text style={styles.otpText}>{digit}</Text>
          </View>
        ))}
      </View>

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <PrimaryButton title="Verify" onPress={handleVerify} loading={isLoading} />

      <View style={styles.resendRow}>
        <Text style={styles.resendText}>Didn't receive the code? </Text>
        {resendCooldown > 0 ? (
          <Text style={styles.cooldownText}>Resend in {resendCooldown}s</Text>
        ) : (
          <TouchableOpacity onPress={handleResend}>
            <Text style={styles.resendLink}>Resend Code</Text>
          </TouchableOpacity>
        )}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, padding: Spacing.xl, paddingTop: Spacing.xxl },
  backButton: { marginBottom: Spacing.lg },
  header: { alignItems: 'center', marginBottom: Spacing.xxl },
  iconContainer: { marginBottom: Spacing.lg },
  title: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.sm, textAlign: 'center' },
  subtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, textAlign: 'center' },
  otpContainer: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: Spacing.xl },
  otpBox: { width: 48, height: 56, borderRadius: BorderRadius.md, borderWidth: 2, borderColor: Colors.border, alignItems: 'center', justifyContent: 'center', backgroundColor: Colors.surface },
  otpBoxFilled: { borderColor: Colors.primary, backgroundColor: Colors.primary + '10' },
  otpText: { fontSize: Typography.fontSize.xl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold },
  error: { color: Colors.error, fontSize: Typography.fontSize.sm, textAlign: 'center', marginBottom: Spacing.md, fontFamily: Typography.fontFamily.regular },
  resendRow: { flexDirection: 'row', justifyContent: 'center', marginTop: Spacing.lg },
  resendText: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  resendLink: { fontSize: Typography.fontSize.sm, color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.medium },
  cooldownText: { fontSize: Typography.fontSize.sm, color: Colors.textTertiary, fontFamily: Typography.fontFamily.regular },
});
