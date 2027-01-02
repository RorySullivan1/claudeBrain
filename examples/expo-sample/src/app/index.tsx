import { Link, useFocusEffect, useTheme } from 'expo-router';
import { useSQLiteContext } from 'expo-sqlite';
import { useCallback, useState } from 'react';
import { Button, FlatList, StyleSheet, Text, View } from 'react-native';

import { loadNotes, type Note } from '@/notes';

export default function NotesScreen() {
  const db = useSQLiteContext();
  const { colors } = useTheme();
  const [notes, setNotes] = useState<Note[] | null>(null);
  const [failed, setFailed] = useState(false);

  const load = useCallback(() => {
    setFailed(false);
    loadNotes(db).then(setNotes, () => setFailed(true));
  }, [db]);
  useFocusEffect(load);

  if (failed) {
    return (
      <View style={styles.centered}>
        <Text style={[styles.text, { color: colors.text }]}>Your notes didn't load.</Text>
        <Button title="Try again" onPress={load} />
      </View>
    );
  }
  return (
    <FlatList
      data={notes ?? []}
      keyExtractor={(note) => String(note.id)}
      contentInsetAdjustmentBehavior="automatic"
      contentContainerStyle={styles.list}
      ListHeaderComponent={
        <Link href="/new-note" asChild>
          <Button title="Add note" />
        </Link>
      }
      ListEmptyComponent={
        notes ? <Text style={[styles.text, { color: colors.text }]}>No notes yet</Text> : undefined
      }
      renderItem={({ item }) => (
        <Text style={[styles.text, styles.row, { color: colors.text, borderColor: colors.border }]}>
          {item.text}
        </Text>
      )}
    />
  );
}

const styles = StyleSheet.create({
  centered: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 12 },
  list: { padding: 16 },
  text: { fontSize: 17, textAlign: 'center' },
  row: { textAlign: 'left', paddingVertical: 14, borderBottomWidth: StyleSheet.hairlineWidth },
});
