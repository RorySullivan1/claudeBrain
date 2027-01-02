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
