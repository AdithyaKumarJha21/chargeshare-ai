export const VERIFICATION_NOTE =
  'This is not an electrical safety check or certification.';

export function verificationLabel(status: string): string {
  switch (status) {
    case 'self_reported':
      return 'Host-reported';
    case 'under_review':
      return 'Under review';
    case 'verified':
      return 'Checked by ChargeShare (listing details only)';
    default:
      return 'Unknown status';
  }
}
