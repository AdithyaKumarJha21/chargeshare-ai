import { render } from '@testing-library/react-native';
import { beforeEach, describe, expect, it, jest } from '@jest/globals';

process.env.EXPO_PUBLIC_API_URL = 'http://localhost:8000///';

const mockGetSession = jest.fn<
  () => Promise<{ data: { session: { access_token: string } } }>
>();
const mockFetch = jest.fn<() => Promise<unknown>>();

jest.mock('../src/lib/supabase', () => ({
  supabase: {
    auth: {
      getSession: mockGetSession,
    },
  },
}));

describe('apiFetch', () => {
  beforeEach(() => {
    mockFetch.mockClear();
    mockGetSession.mockClear();
    mockGetSession.mockResolvedValue({
      data: { session: { access_token: 'test-token' } },
    });
    globalThis.fetch = mockFetch as unknown as typeof fetch;
  });

  async function requestProfile() {
    mockFetch.mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ ok: true }),
    });
    const { apiFetch } = require('../src/lib/api') as typeof import('../src/lib/api');

    await apiFetch('/profiles/me');
  }

  it('strips a trailing slash from the API URL', async () => {
    await requestProfile();
    const [url] = mockFetch.mock.calls[0] as unknown as [
      string,
      RequestInit,
    ];
    expect(url).toBe('http://localhost:8000/profiles/me');
    expect(url).not.toContain('//profiles');
  });

  it('sends Authorization: Bearer <token> from the mocked session', async () => {
    await requestProfile();
    const [, requestInit] = mockFetch.mock.calls[0] as unknown as [
      string,
      RequestInit,
    ];
    expect(new Headers(requestInit.headers).get('Authorization')).toBe(
      'Bearer test-token',
    );
  });

  it('maps non-2xx responses to a typed error with status and detail', async () => {
    mockFetch.mockResolvedValue({
      ok: false,
      status: 404,
      json: async () => ({ detail: 'Profile not found' }),
    });
    const { apiFetch, ApiError } = require('../src/lib/api') as typeof import('../src/lib/api');

    const request = apiFetch('/profiles/me');

    await expect(request).rejects.toMatchObject({
      status: 404,
      detail: 'Profile not found',
    });
    await expect(request).rejects.toBeInstanceOf(ApiError);
  });
});

describe('SimulationBanner', () => {
  it('renders the exact required text', async () => {
    const { SimulationBanner } = require('../src/components/SimulationBanner') as typeof import('../src/components/SimulationBanner');
    const { getByText } = await render(<SimulationBanner />);

    expect(
      getByText(
        'Simulated. No real electricity is delivered and no real payment is made.',
      ),
    ).toBeTruthy();
  });
});
