import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert, TextInput } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, MemberCard, ContributionRow, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime } from '../../utils/helpers';
import { Room, VoteResult, Cycle } from '../../types';

export default function CreateRoomScreen() {
  const router = useRouter();
  const { createRoom } = useRooms();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [amount, setAmount] = useState('');
  const [frequency, setFrequency] = useState<'daily' | 'weekly'>('weekly');
  const [day, setDay] = useState('Monday');
  const [maxMembers, setMaxMembers] = useState('5');
  const [error, setError] = useState('');

  const handleCreate = () => {
    setError('');
    if (!name) { setError('Please enter a room name'); return; }
    const amt = parseFloat(amount);
    if (isNaN(amt) || amt <= 0) { setError('Please enter a valid amount'); return; }
    const max = parseInt(maxMembers);
    if (isNaN(max) || max < 2 || max > 10) { setError('Members must be between 2 and 10'); return; }
    const room = createRoom({
      name,
      description,
      amount: amt,
      frequency,
      day: frequency === 'weekly' ? day : undefined,
      maxMembers: max,
    });
    router.replace(`/room/${room.id}`);
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Create Room" showBack onBack={() => router.back()} />
      <View style={styles.form}>
        <Text style={styles.sectionTitle}>Room Details</Text>
        <InputField label="Room Name" placeholder="e.g. Makola Traders" value={name} onChangeText={setName} />
        <InputField label="Description" placeholder="A short description of your susu group" value={description} onChangeText={setDescription} multiline />

        <Text style={styles.sectionTitle}>Contribution</Text>
        <InputField label="Contribution Amount (GHS)" placeholder="200" value={amount} onChangeText={setAmount} keyboardType="numeric" />
        <Text style={styles.label}>Frequency</Text>
        <View style={styles.frequencyRow}>
          {(['daily', 'weekly'] as const).map((f) => (
            <TouchableOpacity key={f} style={[styles.frequencyButton, frequency === f && styles.frequencyButtonActive]} onPress={() => setFrequency(f)}>
              <Text style={[styles.frequencyText, frequency === f && styles.frequencyTextActive]}>
                {f === 'daily' ? 'Daily' : 'Weekly'}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
        {frequency === 'weekly' && (
          <View style={styles.dayRow}>
            {['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].map((d) => (
              <TouchableOpacity key={d} style={[styles.dayButton, day === d && styles.dayButtonActive]} onPress={() => setDay(d)}>
                <Text style={[styles.dayText, day === d && styles.dayTextActive]}>{d.slice(0, 3)}</Text>
              </TouchableOpacity>
            ))}
          </View>
        )}

        <Text style={styles.sectionTitle}>Members</Text>
        <InputField label="Maximum Members" placeholder="5" value={maxMembers} onChangeText={setMaxMembers} keyboardType="numeric" />
        <Text style={styles.helperText}>Minimum 2, Maximum 10 members</Text>

        <Text style={styles.sectionTitle}>Voting</Text>
        <View style={styles.infoCard}>
          <Ionicons name="information-circle" size={20} color={Colors.primary} />
          <Text style={styles.infoText}>Members vote for an eligible participant to receive each round's payout.</Text>
        </View>

        <Text style={styles.sectionTitle}>Room Rules</Text>
        <View style={styles.rulesList}>
          {[
            'Every member contributes before payout.',
            'A member can receive only once during a cycle.',
            'Previous recipients cannot be voted for again.',
            'All votes are recorded.',
            'Every member receives once before the cycle ends.',
          ].map((rule, i) => (
            <View key={i} style={styles.ruleItem}>
              <View style={styles.ruleBullet} />
              <Text style={styles.ruleText}>{rule}</Text>
            </View>
          ))}
        </View>

        {error ? <Text style={styles.error}>{error}</Text> : null}
        <PrimaryButton title="Create Susu Room" onPress={handleCreate} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  form: { padding: Spacing.lg },
  sectionTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginTop: Spacing.lg, marginBottom: Spacing.md },
  label: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, marginBottom: Spacing.sm, fontFamily: Typography.fontFamily.medium },
  frequencyRow: { flexDirection: 'row', gap: Spacing.sm, marginBottom: Spacing.md },
  frequencyButton: { flex: 1, paddingVertical: Spacing.md, borderRadius: BorderRadius.md, borderWidth: 1, borderColor: Colors.border, alignItems: 'center' },
  frequencyButtonActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  frequencyText: { color: Colors.textSecondary, fontWeight: Typography.fontWeight.medium, fontFamily: Typography.fontFamily.medium },
  frequencyTextActive: { color: Colors.white, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.semibold },
  dayRow: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: Spacing.md },
  dayButton: { flex: 1, paddingVertical: Spacing.sm, borderRadius: BorderRadius.sm, borderWidth: 1, borderColor: Colors.border, alignItems: 'center', marginHorizontal: 2 },
  dayButtonActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  dayText: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, fontWeight: Typography.fontWeight.medium, fontFamily: Typography.fontFamily.medium },
  dayTextActive: { color: Colors.white, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.semibold },
  helperText: { fontSize: Typography.fontSize.sm, color: Colors.textTertiary, marginTop: 4, fontFamily: Typography.fontFamily.regular },
  infoCard: { flexDirection: 'row', alignItems: 'center', backgroundColor: Colors.primary + '10', padding: Spacing.md, borderRadius: BorderRadius.md, gap: Spacing.sm },
  infoText: { flex: 1, fontSize: Typography.fontSize.sm, color: Colors.primary, fontFamily: Typography.fontFamily.regular },
  rulesList: { gap: Spacing.sm },
  ruleItem: { flexDirection: 'row', alignItems: 'flex-start', gap: Spacing.sm },
  ruleBullet: { width: 6, height: 6, borderRadius: 3, backgroundColor: Colors.primary, marginTop: 6 },
  ruleText: { flex: 1, fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  error: { color: Colors.error, fontSize: Typography.fontSize.sm, textAlign: 'center', marginVertical: Spacing.md, fontFamily: Typography.fontFamily.regular },
});
