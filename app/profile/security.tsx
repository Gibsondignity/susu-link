import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime, generateTransactionRef } from '../../utils/helpers';

export default function SecurityScreen() {
  const router = useRouter();
  const { user, updateUser } = useAuth();
  const [biometric, setBiometric] = useState(user?.security.biometricEnabled || false);
  const [appPin, setAppPin] = useState(user?.security.appPinEnabled || false);

  const toggleBiometric = () => {
    const newVal = !biometric;
    setBiometric(newVal);
    updateUser({ security: { ...user!.security, biometricEnabled: newVal } });
    Alert.alert('Biometric Login', newVal ? 'Biometric login enabled.' : 'Biometric login disabled.');
  };

  const toggleAppPin = () => {
    const newVal = !appPin;
    setAppPin(newVal);
    updateUser({ security: { ...user!.security, appPinEnabled: newVal } });
    Alert.alert('App PIN', newVal ? 'App PIN enabled.' : 'App PIN disabled.');
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Security" showBack onBack={() => router.back()} />
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Login</Text>
        <View style={styles.card}>
          <View style={styles.menuItem}>
            <View style={styles.menuInfo}>
              <Ionicons name="finger-print" size={20} color={Colors.textSecondary} />
              <View style={styles.menuTextInfo}>
                <Text style={styles.menuTitle}>Biometric Login</Text>
                <Text style={styles.menuSubtitle}>Use fingerprint or Face ID</Text>
              </View>
            </View>
            <TouchableOpacity onPress={toggleBiometric} style={[styles.toggle, biometric && styles.toggleActive]}>
              <View style={[styles.toggleKnob, biometric && styles.toggleKnobActive]} />
            </TouchableOpacity>
          </View>
          <View style={styles.divider} />
          <View style={styles.menuItem}>
            <View style={styles.menuInfo}>
              <Ionicons name="keypad" size={20} color={Colors.textSecondary} />
              <View style={styles.menuTextInfo}>
                <Text style={styles.menuTitle}>App PIN</Text>
                <Text style={styles.menuSubtitle}>4-digit PIN for quick access</Text>
              </View>
            </View>
            <TouchableOpacity onPress={toggleAppPin} style={[styles.toggle, appPin && styles.toggleActive]}>
              <View style={[styles.toggleKnob, appPin && styles.toggleKnobActive]} />
            </TouchableOpacity>
          </View>
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Account</Text>
        <View style={styles.card}>
          <TouchableOpacity style={styles.menuItem} onPress={() => {}}>
            <View style={styles.menuInfo}>
              <Ionicons name="lock-closed" size={20} color={Colors.textSecondary} />
              <Text style={styles.menuTitle}>Change Password</Text>
            </View>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.menuItem} onPress={() => {}}>
            <View style={styles.menuInfo}>
              <Ionicons name="time" size={20} color={Colors.textSecondary} />
              <Text style={styles.menuTitle}>Login Activity</Text>
            </View>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.menuItem} onPress={() => {}}>
            <View style={styles.menuInfo}>
              <Ionicons name="log-out" size={20} color={Colors.textSecondary} />
              <Text style={styles.menuTitle}>Sign out from other devices</Text>
            </View>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  section: { paddingHorizontal: Spacing.lg, marginBottom: Spacing.xl },
  sectionTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.md },
  card: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, ...Shadows.sm },
  menuItem: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: Spacing.md },
  menuInfo: { flexDirection: 'row', alignItems: 'center', gap: Spacing.md, flex: 1 },
  menuTextInfo: { flex: 1 },
  menuTitle: { fontSize: Typography.fontSize.md, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  menuSubtitle: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginTop: 2 },
  divider: { height: 1, backgroundColor: Colors.border, marginLeft: Spacing.lg + 20 },
  toggle: { width: 50, height: 28, borderRadius: 14, backgroundColor: Colors.border, padding: 2, justifyContent: 'center' },
  toggleActive: { backgroundColor: Colors.primary },
  toggleKnob: { width: 24, height: 24, borderRadius: 12, backgroundColor: Colors.white },
  toggleKnobActive: { alignSelf: 'flex-end' },
});
