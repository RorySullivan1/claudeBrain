# A small Expo app that saves notes

Two screens, notes that are still there after a restart, and the three kinds of test. This exact code passed
every check on Linux, and was built and used in an iPhone simulator on 2027-01-02, with Expo SDK 58. Copy the
shape, not the notes.

It starts from `create-expo-app` after `reset-project`, plus `npx expo install expo-sqlite` and the test packages
in the skill.

## `src/notes.ts`

The rule and the saved data, with no screen code. `MIGRATIONS` is the history of the table: add to its end.

```ts
import type { SQLiteDatabase } from 'expo-sqlite';

export type Note = { id: number; text: string };

/** The note as it will be saved, or null when there is nothing worth saving. */
export function cleanNote(text: string): string | null {
  return text.trim() || null;
}

// One entry per version of the saved data. Add to the end; never edit one that has shipped.
const MIGRATIONS = ['CREATE TABLE notes (id INTEGER PRIMARY KEY NOT NULL, text TEXT NOT NULL)'];

export async function migrate(db: SQLiteDatabase) {
  const row = await db.getFirstAsync<{ user_version: number }>('PRAGMA user_version');
  for (let version = row?.user_version ?? 0; version < MIGRATIONS.length; version++) {
    await db.withTransactionAsync(async () => {
      await db.execAsync(MIGRATIONS[version]);
      await db.execAsync(`PRAGMA user_version = ${version + 1}`);
    });
  }
}

export function loadNotes(db: SQLiteDatabase) {
  return db.getAllAsync<Note>('SELECT id, text FROM notes ORDER BY id DESC');
}

export function saveNote(db: SQLiteDatabase, text: string) {
  return db.runAsync('INSERT INTO notes (text) VALUES (?)', text);
}
```

## `src/app/_layout.tsx`

Opens the database once, before any screen appears, and lists the screens.

```tsx
import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { SQLiteProvider } from 'expo-sqlite';
import { useColorScheme } from 'react-native';

import { migrate } from '@/notes';

export default function RootLayout() {
  const dark = useColorScheme() === 'dark';
  return (
    <ThemeProvider value={dark ? DarkTheme : DefaultTheme}>
      <SQLiteProvider databaseName="notes.db" onInit={migrate}>
        <Stack>
          <Stack.Screen name="index" options={{ title: 'Notes' }} />
          <Stack.Screen name="new-note" options={{ title: 'New note', presentation: 'modal' }} />
        </Stack>
      </SQLiteProvider>
    </ThemeProvider>
  );
}
```

## `src/app/index.tsx`

The list, with its empty and failed states. `useFocusEffect` loads it again after a note is added.

```tsx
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
```

## `src/app/new-note.tsx`

The form. `contentInsetAdjustmentBehavior` keeps the title bar off the text field. A failed save leaves the text where it is.

```tsx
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
```

## `__tests__/notes-test.ts`

A rule, tested on its own.

```ts
import { cleanNote } from '@/notes';

test('a blank note is not worth saving', () => {
  expect(cleanNote('  \n ')).toBeNull();
});

test('spaces around a note are dropped', () => {
  expect(cleanNote(' buy milk ')).toBe('buy milk');
});
```

## `__tests__/screens-test.tsx`

Both screens together, with a stand-in for the database. Names that `jest.mock` uses must start with `mock`. `userEvent` comes from the testing library, not from `expo-router`.

```tsx
import { userEvent } from '@testing-library/react-native';
import { renderRouter, screen } from 'expo-router/testing-library';

const mockSaved: { id: number; text: string }[] = [];
const mockDb = {
  getAllAsync: async () => [...mockSaved].reverse(),
  runAsync: async (_sql: string, text: string) => mockSaved.push({ id: mockSaved.length + 1, text }),
};
jest.mock('expo-sqlite', () => ({
  SQLiteProvider: ({ children }: { children: React.ReactNode }) => children,
  useSQLiteContext: () => mockDb,
}));

test('a new note shows up in the list', async () => {
  const user = userEvent.setup();
  await renderRouter('./src/app');
  expect(await screen.findByText('No notes yet')).toBeOnTheScreen();

  await user.press(screen.getByText('Add note'));
  expect(screen.getByRole('button', { name: 'Save note' })).toBeDisabled();
  await user.type(screen.getByLabelText('Note'), 'Buy milk');
  await user.press(screen.getByText('Save note'));

  expect(await screen.findByText('Buy milk')).toBeOnTheScreen();
});
```

## `.maestro/save-note.yml`

The real app, used as a person would, with the real database. This is the only test that proves the note is saved.

```yaml
appId: com.example.exposample
name: A saved note is still there after a restart
---
- launchApp:
    clearState: true
- extendedWaitUntil:
    visible: "No notes yet"
    timeout: 120000
- takeScreenshot: No notes
- tapOn: "Add note"
- tapOn:
    id: "note-text"
- inputText: "Buy milk"
- takeScreenshot: Writing a note
- tapOn: "Save note"
- assertVisible: "Buy milk"
- killApp
- launchApp
- extendedWaitUntil:
    visible: "Buy milk"
    timeout: 120000
- takeScreenshot: After a restart
```
