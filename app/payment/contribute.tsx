import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PLATFORM_FEE_PERCENTAGE } from '../../constants';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, AppHeader, AmountDisplay } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime, generateTransactionRef } from '../../utils/helpers';

export default function ContributeScreen() {
  const router = useRouter();
  const { roomId } = useLocalSearchParams<{ roomId: string }>();
  const { rooms, selectedRoom, setSelectedRoom } = useRooms();
  const { user } = useAuth();
  const [method, setMethod] = useState('MTN Mobile Money');
  const [mobileNumber, setMobileNumber] = useState(user?.payoutAccount?.number || '');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const room = selectedRoom?.id === roomId ? selectedRoom : rooms.find((r) => r.id === roomId);
  if (!room) {
    return (
      <View style={styles.container}>
        <AppHeader title="Make Contribution" showBack onBack={() => router.back()} />
        <EmptyState title="Room not found" description="The room could not be found." />
      </View>
    );
  }

  const fee = (room.contributionAmount * PLATFORM_FEE_PERCENTAGE) / 100;
  const total = room.contributionAmount + fee;
  const member = room.members.find((m) => m.userId === user?.id);

  const handlePay = async () => {
    setError('');
    if (!mobileNumber || mobileNumber.length < 10) {
      setError('Please enter a valid mobile money number');
      return;
    }
    setLoading(true);
    const result = await useRooms().makeContribution(room.id, method);
    setLoading(false);
    if (result.success) {
      router.push({ pathname: '/payment/success', params: { roomId: room.id, amount: room.contributionAmount.toString(), method, transactionRef: result.transactionRef } });
    } else {
      setError('Payment failed. Please try again.');
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Make Contribution" showBack onBack={() => router.back()} />
      <View style={styles.roomInfo}>
        <Text style={styles.roomName}>{room.name}</Text>
        <Text style={styles.roomDetails}>Round {room.currentRound} · {room.frequency === 'daily' ? 'Daily' : `Weekly · ${room.contributionDay}`}</Text>
      </View>

      <View style={styles.amountCard}>
        <Text style={styles.amountLabel}>Amount</Text>
        <AmountDisplay amount={room.contributionAmount} size="xl" />
        <View style={styles.feeRow}>
          <Text style={styles.feeLabel}>Platform fee ({PLATFORM_FEE_PERCENTAGE}%)</Text>
          <Text style={styles.feeAmount}>{formatCurrency(fee)}</Text>
        </View>
        <View style={styles.totalRow}>
          <Text style={styles.totalLabel}>Total</Text>
          <AmountDisplay amount={total} size="lg" />
        </View>
      </View>

      <Text style={styles.sectionTitle}>Payment Method</Text>
      <View style={styles.methodsList}>
        {['MTN Mobile Money', 'Telecel Cash', 'AT Money'].map((m) => (
          <TouchableOpacity
            key={m}
            style={[styles.methodCard, method === m && styles.methodCardActive]}
            onPress={() => setMethod(m)}
          >
            <View style={[styles.methodRadio, method === m && styles.methodRadioActive]} />
            <Text style={[styles.methodText, method === m && styles.methodTextActive]}>{m}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <Text style={styles.sectionTitle}>Mobile Money Number</Text>
      <InputField
        placeholder="024 XXX XXXX"
        value={mobileNumber}
        onChangeText={setMobileNumber}
        keyboardType="phone-pad"
        error={error}
      />

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <PrimaryButton title={`Pay ${formatCurrency(total)}`} onPress={handlePay} loading={loading} style={styles.payButton} />

      <Text style={styles.secureNote}>
        <Ionicons name="lock-closed" size={14} color={Colors.textTertiary} /> Your payment is secure and encrypted
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  roomInfo: { padding: Spacing.lg, paddingBottom: 0 },
  roomName: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: 4 },
  roomDetails: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  amountCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, marginHorizontal: Spacing.lg, ...Shadows.md, marginBottom: Spacing.xl },
  amountLabel: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: Spacing.sm },
  feeRow: { flexDirection: 'row', justifyContent: 'space-between', marginTop: Spacing.md, paddingTop: Spacing.md, borderTopWidth: 1, borderTopColor: Colors.border },
  feeLabel: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  feeAmount: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.medium },
  totalRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: Spacing.sm },
  totalLabel: { fontSize: Typography.fontSize.md, fontWeight: Typography.fontWeight.semibold, color: Colors.text, fontFamily: Typography.fontFamily.semibold },
  sectionTitle: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginHorizontal: Spacing.lg, marginBottom: Spacing.md },
  methodsList: { paddingHorizontal: Spacing.lg, marginBottom: Spacing.xl },
  methodCard: { flexDirection: 'row', alignItems: 'center', padding: Spacing.md, borderRadius: BorderRadius.md, borderWidth: 1, borderColor: Colors.border, marginBottom: Spacing.sm, backgroundColor: Colors.surface },
  methodCardActive: { borderColor: Colors.primary, backgroundColor: Colors.primary + '10' },
  methodRadio: { width: 20, height: 20, borderRadius: 10, borderWidth: 2, borderColor: Colors.border, marginRight: Spacing.md },
  methodRadioActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  methodText: { fontSize: Typography.fontSize.md, color: Colors.text, fontFamily: Typography.fontFamily.medium },
  methodTextActive: { color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.semibold },
  payButton: { marginHorizontal: Spacing.lg },
  secureNote: { textAlign: 'center', marginTop: Spacing.lg, color: Colors.textTertiary, fontSize: Typography.fontSize.xs, fontFamily: Typography.fontFamily.regular },
  error: { color: Colors.error, fontSize: Typography.fontSize.sm, textAlign: 'center', marginHorizontal: Spacing.lg, marginBottom: Spacing.md, fontFamily: Typography.fontFamily.regular },
});
