import assert from 'node:assert/strict';
import test from 'node:test';
import { csv } from '../src/reportCsv.ts';

test('CSV quotes Unicode, delimiters, embedded quotes, newlines and blank data', () => {
  assert.equal(csv(['Subject', 'Room', 'Period'], [['Café, "Mécanique"\n続き', null, 3]]),
    '\ufeff"Subject","Room","Period"\r\n"Café, ""Mécanique""\n続き","","3"\r\n');
});

test('CSV escapes formula-like user text, including leading whitespace and tabs', () => {
  assert.equal(csv(['Text'], [['=SUM(1,2)'], ['  +9'], ['@cmd'], ['-5'], ['\ttext'], [-5]]),
    '\ufeff"Text"\r\n"\'=SUM(1,2)"\r\n"\'  +9"\r\n"\'@cmd"\r\n"\'-5"\r\n"\'\ttext"\r\n"-5"\r\n');
});
