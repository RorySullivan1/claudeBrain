import { useRouter, useTheme } from 'expo-router';
import { useSQLiteContext } from 'expo-sqlite';
import { useState } from 'react';
import { Alert, Button, ScrollView, StyleSheet, TextInput } from 'react-native';

import { cleanNote, saveNote } from '@/notes';

export default function NewNoteScreen() {
  const db = useSQLiteContext();
  const router = useRouter();
  const { colors } = useTheme();
  const [text, setText] = useState('');
  const note = cleanNote(text);

  async function save() {
    if (!note) return;
    try {
      await saveNote(db, note);
      router.back();
    } catch {
      Alert.alert("Your note wasn't saved", 'It is still here. Try again.');
    }
  }

  return (
    <ScrollView
      contentInsetAdjustmentBehavior="automatic"
      contentContainerStyle={styles.form}
      keyboardShouldPersistTaps="handled">
      <TextInput
        accessibilityLabel="Note"
        testID="note-text"
        autoFocus
        multiline
        value={text}
        onChangeText={setText}
        placeholder="Write something"
        style={[styles.input, { color: colors.text, borderColor: colors.border }]}
      />
      <Button title="Save note" onPress={save} disabled={!note} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  form: { padding: 16, gap: 12 },
  input: { fontSize: 17, minHeight: 88, padding: 12, borderWidth: 1, borderRadius: 10 },
});
