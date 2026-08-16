import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert, TextInput } from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, SecondaryButton, InputField, StatusBadge, ProgressBar, EmptyState, MemberCard, ContributionRow, AppHeader, AmountDisplay, Avatar } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../context/AuthContext';
import { useRooms } from '../../context/RoomContext';
import { formatCurrency, formatDateTime } from '../../utils/helpers';
import { Room, VoteResult, Cycle } from '../../types';

export default function JoinRequestsScreen() {
  const router = useRouter();
  const { selectedRoom, approveJoinRequest, rejectJoinRequest } = useRooms();

  if (!selectedRoom) {
    return (
      <View style={styles.container}>
        <AppHeader title="Join Requests" showBack onBack={() => router.back()} />
        <EmptyState title="No room selected" description="Select a room to view join requests." />
      </View>
    );
  }

  const pendingRequests = selectedRoom.joinRequests.filter((r) => r.status === 'pending');

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Join Requests" showBack onBack={() => router.back()} />
      {pendingRequests.length === 0 ? (
        <EmptyState title="No pending requests" description="New join requests will appear here." />
      ) : (
        <View style={styles.list}>
          {pendingRequests.map((request) => (
            <View key={request.id} style={styles.requestCard}>
              <View style={styles.requestHeader}>
                <Avatar name={request.name} size={48} />
                <View style={styles.requestInfo}>
                  <Text style={styles.requestName}>{request.name}</Text>
                  <Text style={styles.requestPhone}>{request.phone}</Text>
                  <View style={styles.requestMeta}>
                    <StatusBadge label={request.verified ? 'Verified' : 'Unverified'} type={request.verified ? 'success' : 'warning'} />
                    <Text style={styles.requestHistory}>Susu history: {request.susuHistory}</Text>
                  </View>
                </View>
              </View>
              <View style={styles.requestActions}>
                <PrimaryButton title="Approve" onPress={() => { approveJoinRequest(selectedRoom.id, request.id); Alert.alert('Approved', `${request.name} has been added to the room.`); }} style={styles.approveButton} />
                <SecondaryButton title="Reject" onPress={() => { rejectJoinRequest(selectedRoom.id, request.id); Alert.alert('Rejected', `${request.name}'s request has been rejected.`); }} variant="outline" style={styles.rejectButton} />
              </View>
            </View>
          ))}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  list: { paddingHorizontal: Spacing.lg },
  requestCard: { backgroundColor: Colors.surface, borderRadius: BorderRadius.lg, padding: Spacing.lg, ...Shadows.md, marginBottom: Spacing.lg },
  requestHeader: { flexDirection: 'row', marginBottom: Spacing.md },
  requestInfo: { flex: 1, marginLeft: Spacing.md },
  requestName: { fontSize: Typography.fontSize.lg, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: 4 },
  requestPhone: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular, marginBottom: Spacing.sm },
  requestMeta: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm },
  requestHistory: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontFamily: Typography.fontFamily.regular },
  requestActions: { flexDirection: 'row', gap: Spacing.sm },
  approveButton: { flex: 1 },
  rejectButton: { flex: 1 },
});
