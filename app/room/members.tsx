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

export default function MembersScreen() {
  const router = useRouter();
  const { selectedRoom } = useRooms();
  const { user } = useAuth();

  if (!selectedRoom) {
    return (
      <View style={styles.container}>
        <AppHeader title="Members" showBack onBack={() => router.back()} />
        <EmptyState title="No room selected" description="Select a room to view members." />
      </View>
    );
  }

  const isAdmin = selectedRoom.adminId === user?.id;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <AppHeader title="Members" showBack onBack={() => router.back()} />
      <View style={styles.list}>
        {selectedRoom.members.map((member) => (
          <MemberCard key={member.id} member={member} showRole />
        ))}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { flexGrow: 1, paddingBottom: Spacing.xxl },
  list: { paddingHorizontal: Spacing.lg },
});
