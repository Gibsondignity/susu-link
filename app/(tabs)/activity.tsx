import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { TransactionCard, EmptyState } from '../../components/ui';
import { mockTransactions } from '../../data/mockData';
import { Ionicons } from '@expo/vector-icons';
import { Transaction } from '../../types';

type FilterType = 'all' | 'contributions' | 'payouts' | 'room_activity';

export default function ActivityScreen() {
  const [filter, setFilter] = useState<FilterType>('all');

  const filtered = mockTransactions.filter((t) => {
    if (filter === 'all') return true;
    return t.type === filter;
  });

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <Text style={styles.title}>Activity</Text>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.filters}>
        {(['all', 'contributions', 'payouts', 'room_activity'] as FilterType[]).map((f) => (
          <TouchableOpacity
            key={f}
            style={[styles.filterChip, filter === f && styles.filterChipActive]}
            onPress={() => setFilter(f)}
          >
            <Text style={[styles.filterText, filter === f && styles.filterTextActive]}>
              {f === 'all' ? 'All' : f === 'contributions' ? 'Contributions' : f === 'payouts' ? 'Payouts' : 'Room Activity'}
            </Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      {filtered.length === 0 ? (
        <EmptyState title="No activity yet" description="Your transactions will appear here." />
      ) : (
        <View style={styles.list}>
          {filtered.map((txn) => (
            <TransactionCard key={txn.id} transaction={txn} />
          ))}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.lg, paddingBottom: Spacing.xxl },
  title: { fontSize: Typography.fontSize.xxl, fontWeight: Typography.fontWeight.bold, color: Colors.text, fontFamily: Typography.fontFamily.bold, marginBottom: Spacing.lg },
  filters: { marginBottom: Spacing.lg, gap: Spacing.sm },
  filterChip: { paddingHorizontal: Spacing.md, paddingVertical: Spacing.sm, borderRadius: BorderRadius.round, backgroundColor: Colors.surface, borderWidth: 1, borderColor: Colors.border, marginRight: Spacing.sm },
  filterChipActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  filterText: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, fontWeight: Typography.fontWeight.medium, fontFamily: Typography.fontFamily.medium },
  filterTextActive: { color: Colors.white },
  list: {},
});
