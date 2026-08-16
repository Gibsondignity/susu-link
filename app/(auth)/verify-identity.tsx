import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
import { useRouter } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';

export default function VerifyIdentityScreen() {
  const router = useRouter();
  const { verifyIdentity, isLoading, user } = useAuth();
  const [fullName, setFullName] = useState(user ? `${user.firstName} ${user.lastName}` : '');
  const [dob, setDob] = useState('');
  const [ghanaCardPin, setGhanaCardPin] = useState('');
  const [region, setRegion] = useState('');
  const [digitalAddress, setDigitalAddress] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  const handleVerify = async () => {
    setError('');
    if (!fullName || !dob || !ghanaCardPin || !region || !digitalAddress) {
      setError('Please fill in all fields');
      return;
    }
    const result = await verifyIdentity({ fullName, dob, ghanaCardPin, region, digitalAddress });
    if (result) {
      setSuccess(true);
      setTimeout(() => {
        router.replace('/(tabs)/home');
      }, 2000);
    }
  };

  if (success) {
    return (
      <View style={styles.container}>
        <View style={styles.successContainer}>
          <View style={styles.successIcon}>
            <Ionicons name="checkmark-circle" size={64} color={Colors.success} />
          </View>
          <Text style={styles.successTitle}>Identity Verified</Text>
          <Text style={styles.successMessage}>Your identity has been successfully verified.</Text>
        </View>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
        <Ionicons name="arrow-back" size={24} color={Colors.text} />
      </TouchableOpacity>

      <View style={styles.header}>
        <Text style={styles.title}>Verify Your Identity</Text>
        <Text style={styles.subtitle}>We verify members to make susu groups safer and more trustworthy.</Text>
      </View>

      <View style={styles.stepsContainer}>
        <View style={[styles.step, styles.stepCompleted]}>
          <View style={styles.stepCircle}><Ionicons name="checkmark" size={20} color={Colors.white} /></View>
          <Text style={styles.stepLabel}>Personal Details</Text>
        </View>
        <View style={styles.stepLine} />
        <View style={[styles.step, styles.stepActive]}>
          <View style={[styles.stepCircle, styles.stepCircleActive]}><Text style={styles.stepNumber}>2</Text></View>
          <Text style={[styles.stepLabel, styles.stepLabelActive]}>Ghana Card</Text>
        </View>
        <View style={styles.stepLine} />
        <View style={styles.step}>
          <View style={styles.stepCircleInactive}><Text style={styles.stepNumber}>3</Text></View>
          <Text style={styles.stepLabel}>Payout Account</Text>
        </View>
      </View>

      <View style={styles.form}>
        <InputField label="Full Legal Name" placeholder="Kwame Asante" value={fullName} onChangeText={setFullName} />
        <InputField label="Date of Birth" placeholder="DD/MM/YYYY" value={dob} onChangeText={setDob} />
        <InputField label="Ghana Card PIN / Identity Number" placeholder="GHA-XXXXXXXX-X" value={ghanaCardPin} onChangeText={setGhanaCardPin} />
        <InputField label="Region" placeholder="Greater Accra" value={region} onChangeText={setRegion} />
        <InputField label="Digital Address" placeholder="GA-123-4567" value={digitalAddress} onChangeText={setDigitalAddress} />

        <View style={styles.secureNote}>
          <Ionicons name="lock-closed" size={16} color={Colors.primary} />
          <Text style={styles.secureNoteText}>Your information is securely encrypted and never shared.</Text>
        </View>

        {error ? <Text style={styles.error}>{error}</Text> : null}

        <PrimaryButton title="Verify Identity" onPress={handleVerify} loading={isLoading} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, padding: Spacing.xl, paddingTop: Spacing.xxl },
  backButton: { marginBottom: Spacing.lg },
  header: { marginBottom: Spacing.xxl },
  title: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.sm },
  subtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, lineHeight: Typography.lineHeight.md },
  stepsContainer: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: Spacing.xxl, paddingHorizontal: Spacing.sm },
  step: { alignItems: 'center', flex: 1 },
  stepCompleted: { opacity: 1 },
  stepActive: { opacity: 1 },
  stepLine: { flex: 1, height: 2, backgroundColor: Colors.border, marginHorizontal: Spacing.sm, marginBottom: 20 },
  stepCircle: { width: 32, height: 32, borderRadius: 16, backgroundColor: Colors.success, alignItems: 'center', justifyContent: 'center', marginBottom: Spacing.sm },
  stepCircleActive: { backgroundColor: Colors.primary, borderWidth: 2, borderColor: Colors.primary },
  stepCircleInactive: { width: 32, height: 32, borderRadius: 16, backgroundColor: Colors.border, alignItems: 'center', justifyContent: 'center', marginBottom: Spacing.sm },
  stepNumber: { fontSize: Typography.fontSize.sm, fontWeight: Typography.fontWeight.bold, color: Colors.textSecondary },
  stepLabel: { fontSize: Typography.fontSize.xs, color: Colors.textTertiary, textAlign: 'center', fontFamily: Typography.fontFamily.regular },
  stepLabelActive: { color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.medium },
  form: { flex: 1 },
  secureNote: { flexDirection: 'row', alignItems: 'center', backgroundColor: Colors.primary + '10', padding: Spacing.md, borderRadius: BorderRadius.md, marginVertical: Spacing.lg, gap: Spacing.sm },
  secureNoteText: { flex: 1, fontSize: Typography.fontSize.sm, color: Colors.primary, fontFamily: Typography.fontFamily.regular },
  error: { color: Colors.error, fontSize: Typography.fontSize.sm, textAlign: 'center', marginBottom: Spacing.md, fontFamily: Typography.fontFamily.regular },
  successContainer: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: Spacing.xxl },
  successIcon: { marginBottom: Spacing.lg },
  successTitle: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.sm },
  successMessage: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, textAlign: 'center', fontFamily: Typography.fontFamily.regular },
});
