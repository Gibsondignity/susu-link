import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime, generateTransactionRef } from '../../utils/helpers';

export default function DisputeScreen() {
  const router = useRouter();
  const { category } = useLocalSearchParams<{ category?: string }>();
  const [room, setRoom] = useState('');
  const [description, setDescription] = useState('');
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = () => {
    if (!description) {
      Alert.alert('Error', 'Please describe your issue.');
      return;
    }
    setSubmitted(true);
  };

  if (submitted) {
    return (
      <View style={styles.container}>
        <View style={styles.successContainer}>
          <Ionicons name="checkmark-circle" size={64} color={Colors.success} />
          <Text style={styles.successTitle}>Report Submitted</Text>
          <Text style={styles.successMessage}>Our team will review your report and get back to you within 24 hours.</Text>
          <PrimaryButton title="Back to Home" onPress={() => router.replace('/(tabs)/home')} style={styles.backButton} />
        </View>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Report Dispute" showBack onBack={() => router.back()} />
      <View style={styles.form}>
        <Text style={styles.sectionTitle}>Issue Details</Text>
        <InputField label="Room (Optional)" placeholder="Makola Traders" value={room} onChangeText={setRoom} />
        <View style={styles.categoryRow}>
          <Text style={styles.categoryLabel}>Category</Text>
          <View style={styles.categoryBadge}>
            <Text style={styles.categoryText}>{category ? category.replace('-', ' ').replace(/\b\w/g, (l) => l.toUpperCase()) : 'General'}</Text>
          </View>
        </View>
        <InputField
          label="Description"
          placeholder="Describe your issue in detail..."
          value={description}
          onChangeText={setDescription}
          multiline
          numberOfLines={6}
          textAlignVertical="top"
        />
        <PrimaryButton title="Submit Report" onPress={handleSubmit} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  form: { padding: Spacing.lg },
  sectionTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.md },
  categoryRow: { marginBottom: Spacing.md },
  categoryLabel: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, marginBottom: Spacing.sm, fontFamily: Typography.fontFamily.medium },
  categoryBadge: { backgroundColor: Colors.primary + '10', paddingHorizontal: Spacing.md, paddingVertical: Spacing.sm, borderRadius: BorderRadius.md, alignSelf: 'flex-start' },
  categoryText: { color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.medium },
  successContainer: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: Spacing.xxl },
  successTitle: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginTop: Spacing.lg, marginBottom: Spacing.sm },
  successMessage: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, textAlign: 'center', marginBottom: Spacing.xxl, fontFamily: Typography.fontFamily.regular },
  backButton: { width: '100%' },
});
