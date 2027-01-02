import { cleanNote } from '@/notes';

test('a blank note is not worth saving', () => {
  expect(cleanNote('  \n ')).toBeNull();
});

test('spaces around a note are dropped', () => {
  expect(cleanNote(' buy milk ')).toBe('buy milk');
});
