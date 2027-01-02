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
