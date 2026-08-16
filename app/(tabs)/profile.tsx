import React from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { Avatar, VerificationBadge, StatusBadge, EmptyState } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';

export default function ProfileScreen() {
  const router = useRouter();
  const { user, logout } = useAuth();

  const handleLogout = () => {
    Alert.alert('Logout', 'Are you sure you want to log out?', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Logout', style: 'destructive', onPress: logout },
    ]);
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <View style={styles.profileHeader}>
        <Avatar name={`${user?.firstName} ${user?.lastName}`} uri={user?.avatar} size={80} />
        <Text style={styles.profileName}>{user?.firstName} {user?.lastName}</Text>
        <Text style={styles.profilePhone}>{user?.phone}</Text>
        <View style={styles.verificationRow}>
          <VerificationBadge verified={user?.isVerified || false} />
          {user?.isVerified && <StatusBadge label="Verified" type="success" />}
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Verification</Text>
        <View style={styles.card}>
          <View style={styles.verificationItem}>
            <View style={styles.verificationInfo}>
              <Ionicons name="person" size={20} color={Colors.primary} />
              <Text style={styles.verificationLabel}>Identity</Text>
            </View>
            <StatusBadge label={user?.verification.identity ? 'Verified' : 'Pending'} type={user?.verification.identity ? 'success' : 'warning'} />
          </View>
          <View style={styles.divider} />
          <View style={styles.verificationItem}>
            <View style={styles.verificationInfo}>
              <Ionicons name="call" size={20} color={Colors.primary} />
              <Text style={styles.verificationLabel}>Phone</Text>
            </View>
            <StatusBadge label={user?.verification.phone ? 'Verified' : 'Pending'} type={user?.verification.phone ? 'success' : 'warning'} />
          </View>
          <View style={styles.divider} />
          <View style={styles.verificationItem}>
            <View style={styles.verificationInfo}>
              <Ionicons name="card" size={20} color={Colors.primary} />
              <Text style={styles.verificationLabel}>Payout Account</Text>
            </View>
            <StatusBadge label={user?.verification.payoutAccount ? 'Verified' : 'Pending'} type={user?.verification.payoutAccount ? 'success' : 'warning'} />
          </View>
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Susu Activity</Text>
        <View style={styles.card}>
          <View style={styles.activityRow}>
            <Text style={styles.activityLabel}>Completed cycles</Text>
            <Text style={styles.activityValue}>{user?.susuActivity.completedCycles}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.activityRow}>
            <Text style={styles.activityLabel}>Active rooms</Text>
            <Text style={styles.activityValue}>{user?.susuActivity.activeRooms}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.activityRow}>
            <Text style={styles.activityLabel}>Contributions</Text>
            <Text style={styles.activityValue}>{user?.susuActivity.contributions}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.activityRow}>
            <Text style={styles.activityLabel}>On-time contributions</Text>
            <Text style={styles.activityValue}>{user?.susuActivity.onTimePercentage}%</Text>
          </View>
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Settings</Text>
        <View style={styles.card}>
          <TouchableOpacity style={styles.menuItem} onPress={() => router.push('/profile/verification')}>
            <Ionicons name="shield-checkmark" size={20} color={Colors.textSecondary} />
            <Text style={styles.menuText}>Personal Information</Text>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.menuItem} onPress={() => router.push('/profile/payment-accounts')}>
            <Ionicons name="card" size={20} color={Colors.textSecondary} />
            <Text style={styles.menuText}>Payment Accounts</Text>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.menuItem} onPress={() => router.push('/profile/security')}>
            <Ionicons name="lock-closed" size={20} color={Colors.textSecondary} />
            <Text style={styles.menuText}>Security</Text>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.menuItem} onPress={() => {}}>
            <Ionicons name="notifications" size={20} color={Colors.textSecondary} />
            <Text style={styles.menuText}>Notification Preferences</Text>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.menuItem} onPress={() => router.push('/profile/support')}>
            <Ionicons name="help-circle" size={20} color={Colors.textSecondary} />
            <Text style={styles.menuText}>Help & Support</Text>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
          <View style={styles.divider} />
          <TouchableOpacity style={styles.menuItem} onPress={() => {}}>
            <Ionicons name="document-text" size={20} color={Colors.textSecondary} />
            <Text style={styles.menuText}>Terms & Privacy</Text>
            <Ionicons name="chevron-forward" size={20} color={Colors.textTertiary} />
          </TouchableOpacity>
        </View>
      </View>

      <TouchableOpacity style={styles.logoutButton} onPress={handleLogout}>
        <Ionicons name="log-out" size={20} color={Colors.error} />
        <Text style={styles.logoutText}>Logout</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.lg, paddingBottom: Spacing.xxl },
  profileHeader: { alignItems: 'center', marginBottom: Spacing.xxl, paddingVertical: Spacing.lg },
  profileName: { fontSize: Typography.fontSize.xl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginTop: Spacing.md },
  profilePhone: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginTop: 4 },
  verificationRow: { flexDirection: 'row', gap: Spacing.sm, marginTop: Spacing.sm },
  section: { marginBottom: Spacing.xl },
  sectionTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.md },
  card: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.sm },
  verificationItem: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: Spacing.sm },
  verificationInfo: { flexDirection: 'row', alignItems: 'center', gap: Spacing.md },
  verificationLabel: { fontSize: Typography.fontSize.md, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  divider: { height: 1, backgroundColor: Colors.border, marginVertical: Spacing.sm },
  activityRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: Spacing.sm },
  activityLabel: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  activityValue: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold },
  menuItem: { flexDirection: 'row', alignItems: 'center', paddingVertical: Spacing.md, gap: Spacing.md },
  menuText: { flex: 1, fontSize: Typography.fontSize.md, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  logoutButton: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: Spacing.sm, padding: Spacing.lg, marginTop: Spacing.md },
  logoutText: { color: Colors.error, fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.semibold },
});
