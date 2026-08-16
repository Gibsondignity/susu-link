import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';

export default function RegisterScreen() {
  const router = useRouter();
  const { register, isLoading } = useAuth();
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [agreeTerms, setAgreeTerms] = useState(false);
  const [error, setError] = useState('');

  const handleRegister = async () => {
    setError('');
    if (!firstName || !lastName) { setError('Please enter your full name'); return; }
    if (!phone || phone.length < 9) { setError('Please enter a valid phone number'); return; }
    if (!email || !email.includes('@')) { setError('Please enter a valid email'); return; }
    if (password.length < 6) { setError('Password must be at least 6 characters'); return; }
    if (password !== confirmPassword) { setError('Passwords do not match'); return; }
    if (!agreeTerms) { setError('Please agree to the Terms and Privacy Policy'); return; }
    const success = await register({ firstName, lastName, phone: '+233 ' + phone, email, password });
    if (success) {
      router.push('/(auth)/otp');
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color={Colors.text} />
        </TouchableOpacity>
        <Text style={styles.title}>Create Account</Text>
        <Text style={styles.subtitle}>Join SusuLink and start saving together</Text>
      </View>

      <View style={styles.form}>
        <InputField label="First Name" placeholder="Kwame" value={firstName} onChangeText={setFirstName} autoCapitalize="words" />
        <InputField label="Last Name" placeholder="Asante" value={lastName} onChangeText={setLastName} autoCapitalize="words" />
        <View style={styles.countryRow}>
          <Text style={styles.countryCode}>+233</Text>
          <View style={styles.divider} />
          <InputField
            placeholder="24 123 4567"
            value={phone}
            onChangeText={setPhone}
            keyboardType="phone-pad"
            containerStyle={{ flex: 1 }}
            error={error && !phone ? error : undefined}
          />
        </View>
        <InputField label="Email" placeholder="kwame@example.com" value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none" />
        <InputField label="Password" placeholder="Create a password" value={password} onChangeText={setPassword} secureTextEntry />
        <InputField label="Confirm Password" placeholder="Repeat your password" value={confirmPassword} onChangeText={setConfirmPassword} secureTextEntry />

        <TouchableOpacity style={styles.termsRow} onPress={() => setAgreeTerms(!agreeTerms)}>
          <View style={[styles.checkbox, agreeTerms && styles.checkboxChecked]}>
            {agreeTerms && <Text style={styles.checkmark}>✓</Text>}
          </View>
          <Text style={styles.termsText}>
            I agree to the <Text style={styles.link}>Terms</Text> and <Text style={styles.link}>Privacy Policy</Text>
          </Text>
        </TouchableOpacity>

        <PrimaryButton title="Create Account" onPress={handleRegister} loading={isLoading} />
        <View style={styles.footer}>
          <Text style={styles.footerText}>Already have an account? </Text>
          <TouchableOpacity onPress={() => router.push('/(auth)/login')}>
            <Text style={styles.footerLink}>Sign In</Text>
          </TouchableOpacity>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, padding: Spacing.xl },
  header: { marginBottom: Spacing.xxl },
  backButton: { marginBottom: Spacing.lg },
  title: { fontSize: Typography.fontSize.xxxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.sm },
  subtitle: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  form: { flex: 1 },
  countryRow: { flexDirection: 'row', alignItems: 'center', marginBottom: Spacing.md },
  countryCode: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.semibold, color: Colors.text, fontFamily: Typography.fontFamily.semibold, marginRight: Spacing.md },
  divider: { width: 1, height: 24, backgroundColor: Colors.border, marginRight: Spacing.md },
  termsRow: { flexDirection: 'row', alignItems: 'center', marginVertical: Spacing.lg },
  checkbox: { width: 20, height: 20, borderRadius: 4, borderWidth: 2, borderColor: Colors.border, marginRight: Spacing.sm, alignItems: 'center', justifyContent: 'center' },
  checkboxChecked: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  checkmark: { color: Colors.white, fontSize: 12, fontWeight: 'bold' },
  termsText: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, flex: 1 },
  link: { color: Colors.primary, fontWeight: Typography.fontWeight.semibold },
  footer: { flexDirection: 'row', justifyContent: 'center', marginTop: Spacing.lg },
  footerText: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  footerLink: { fontSize: Typography.fontSize.md, color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.semibold },
});
