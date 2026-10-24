import { readFileSync } from 'fs';
import { join } from 'path';
import { describe, expect, it } from '@jest/globals';

const driverRoot = join(process.cwd(), 'app', '(driver)');
const privateIdentifiers = [
  'private_address',
  'exact_latitude',
  'exact_longitude',
  'access_instructions',
];

describe('driver access privacy', () => {
  it('keeps access identifiers in the session screen only', () => {
    const sessionSource = readFileSync(join(driverRoot, 'session', '[id].tsx'), 'utf8');
    expect(privateIdentifiers.every((identifier) => sessionSource.includes(identifier))).toBe(true);

    const chargerSource = readFileSync(join(driverRoot, 'charger', '[id].tsx'), 'utf8');
    const searchSource = readFileSync(join(driverRoot, 'search.tsx'), 'utf8');
    for (const identifier of privateIdentifiers) {
      expect(chargerSource).not.toContain(identifier);
      expect(searchSource).not.toContain(identifier);
    }
  });
});
