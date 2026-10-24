import { apiFetch, ApiError } from './api';

export type CreateReviewBody = {
  rating: number;
  comment?: string;
};

export type Review = {
  id: string;
  booking_id: string;
  reviewer_id: string;
  rating: number;
  comment: string | null;
  created_at: string;
};

export async function createReview(
  bookingId: string,
  body: CreateReviewBody,
): Promise<Review> {
  if (typeof bookingId !== 'string' || bookingId.trim() === '') {
    throw new ApiError(422, 'Booking id is required');
  }
  if (!Number.isInteger(body.rating) || body.rating < 1 || body.rating > 5) {
    throw new ApiError(422, 'Rating must be an integer from 1 to 5');
  }
  if (body.comment !== undefined && body.comment.length > 500) {
    throw new ApiError(422, 'Comment must be 500 characters or fewer');
  }
  const payload = body.comment === undefined
    ? { rating: body.rating }
    : { rating: body.rating, comment: body.comment };
  return apiFetch<Review>(
    `/bookings/${encodeURIComponent(bookingId)}/review`,
    { method: 'POST', body: JSON.stringify(payload) },
  );
}
