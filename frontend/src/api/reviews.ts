import { api } from './client';
import type { Review } from '../types';

export function fetchReview(id: string): Promise<Review> {
  return api.get(`/reviews/${id}`);
}

export function rateComment(reviewId: string, commentId: string, rating: 'useful' | 'not_useful'): Promise<void> {
  return api.post(`/reviews/${reviewId}/comments/${commentId}/feedback`, { rating });
}
