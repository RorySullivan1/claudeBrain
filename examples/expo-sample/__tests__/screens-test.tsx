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
