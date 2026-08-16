import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
import { useRouter } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius, Shadows } from '../../constants/theme';
import { PrimaryButton, RoomCard, EmptyState } from '../../components/ui';
import { Ionicons } from '@expo/vector-icons';
import { useRooms } from '../../context/RoomContext';

export default function RoomsScreen() {
  const router = useRouter();
  const { rooms } = useRooms();
  const [activeTab, setActiveTab] = useState<'active' | 'completed'>('active');

  const activeRooms = rooms.filter((r) => r.status === 'active');
  const completedRooms = rooms.filter((r) => r.status === 'completed' || r.status === 'dissolved');
  const displayedRooms = activeTab === 'active' ? activeRooms : completedRooms;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <View style={styles.header}>
        <Text style={styles.title}>My Susu Rooms</Text>
        <View style={styles.headerActions}>
          <TouchableOpacity onPress={() => router.push('/room/join')} style={styles.headerButton}>
            <Ionicons name="enter" size={22} color={Colors.primary} />
          </TouchableOpacity>
          <TouchableOpacity onPress={() => router.push('/room/create')} style={[styles.headerButton, styles.createButton]}>
            <Ionicons name="add" size={22} color={Colors.white} />
          </TouchableOpacity>
        </View>
      </View>

      <View style={styles.tabs}>
        <TouchableOpacity
          style={[styles.tab, activeTab === 'active' && styles.activeTab]}
          onPress={() => setActiveTab('active')}
        >
          <Text style={[styles.tabText, activeTab === 'active' && styles.activeTabText]}>Active</Text>
          {activeTab === 'active' && <View style={styles.tabIndicator} />}
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.tab, activeTab === 'completed' && styles.activeTab]}
          onPress={() => setActiveTab('completed')}
        >
          <Text style={[styles.tabText, activeTab === 'completed' && styles.activeTabText]}>Completed</Text>
          {activeTab === 'completed' && <View style={styles.tabIndicator} />}
        </TouchableOpacity>
      </View>

      {displayedRooms.length === 0 ? (
        <EmptyState
          title={activeTab === 'active' ? 'No active rooms' : 'No completed rooms'}
          description={activeTab === 'active' ? 'Create or join a susu room to get started.' : 'Completed rooms will appear here.'}
          actionLabel="Create Room"
          onAction={() => router.push('/room/create')}
          secondaryActionLabel="Join Room"
          onSecondaryAction={() => router.push('/room/join')}
        />
      ) : (
        <View style={styles.roomsList}>
          {displayedRooms.map((room) => (
            <RoomCard key={room.id} room={room} onPress={() => router.push(`/room/${room.id}`)} />
          ))}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.lg, paddingBottom: Spacing.xxl },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: Spacing.lg },
  title: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold },
  headerActions: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm },
  headerButton: { width: 40, height: 40, borderRadius: BorderRadius.md, alignItems: 'center', justifyContent: 'center', backgroundColor: Colors.surface, borderWidth: 1, borderColor: Colors.border },
  createButton: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  tabs: { flexDirection: 'row', marginBottom: Spacing.lg, backgroundColor: Colors.surface, borderRadius: BorderRadius.md, padding: Spacing.xs },
  tab: { flex: 1, paddingVertical: Spacing.md, alignItems: 'center', position: 'relative' },
  activeTab: {},
  tabText: { fontSize: Typography.fontSize.md, color: Colors.textSecondary, fontWeight: Typography.fontWeight.medium, fontFamily: Typography.fontFamily.medium },
  activeTabText: { color: Colors.primary, fontWeight: Typography.fontWeight.semibold, fontFamily: Typography.fontFamily.semibold },
  tabIndicator: { position: 'absolute', bottom: 0, left: 20, right: 20, height: 3, backgroundColor: Colors.primary, borderRadius: BorderRadius.round },
  roomsList: {},
});
