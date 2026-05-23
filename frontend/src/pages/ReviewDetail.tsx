import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import type { Review } from '../types';
import { fetchReview, rateComment } from '../api/reviews';
import ReviewCommentComponent from '../components/ReviewComment';

export default function ReviewDetail() {
  const { t } = useTranslation();
  const { id } = useParams<{ id: string }>();
  const [review, setReview] = useState<Review | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    fetchReview(id)
      .then(setReview)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600" />
      </div>
    );
  }

  if (!review) {
    return <div className="text-center text-gray-500 py-12">{t('reviewDetail.notFound')}</div>;
  }

  const handleRate = (commentId: string) => (rating: 'useful' | 'not_useful') => {
    if (!id) return;
    rateComment(id, commentId, rating).catch(console.error);
  };

  const blockers = review.comments.filter((c) => c.severity === 'blocker');
  const warnings = review.comments.filter((c) => c.severity === 'warning');
  const suggestions = review.comments.filter((c) => c.severity === 'suggestion');

  const statusStyles: Record<string, string> = {
    completed: 'bg-green-100 text-green-700',
    in_progress: 'bg-blue-100 text-blue-700',
    failed: 'bg-red-100 text-red-700',
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-2">{t('reviewDetail.title')}</h1>
      <div className="flex gap-4 mb-6 text-sm">
        <span className={`px-2 py-1 rounded ${statusStyles[review.status] || 'bg-gray-100 text-gray-600'}`}>
          {review.status}
        </span>
        {review.blocked && (
          <span className="px-2 py-1 rounded bg-red-100 text-red-700 font-medium">
            {t('reviewDetail.mergeBlocked')}
          </span>
        )}
        <span className="px-2 py-1 rounded bg-gray-100 text-gray-600">
          {review.comments.length} {t('reviewDetail.comments')}
        </span>
      </div>

      {blockers.length > 0 && (
        <div className="mb-6">
          <h2 className="text-lg font-semibold text-red-700 mb-2">
            {t('reviewDetail.blockers')} ({blockers.length})
          </h2>
          {blockers.map((c) => (
            <ReviewCommentComponent key={c.id} comment={c} onRate={handleRate(c.id)} />
          ))}
        </div>
      )}

      {warnings.length > 0 && (
        <div className="mb-6">
          <h2 className="text-lg font-semibold text-yellow-700 mb-2">
            {t('reviewDetail.warnings')} ({warnings.length})
          </h2>
          {warnings.map((c) => (
            <ReviewCommentComponent key={c.id} comment={c} onRate={handleRate(c.id)} />
          ))}
        </div>
      )}

      {suggestions.length > 0 && (
        <div className="mb-6">
          <h2 className="text-lg font-semibold text-blue-700 mb-2">
            {t('reviewDetail.suggestions')} ({suggestions.length})
          </h2>
          {suggestions.map((c) => (
            <ReviewCommentComponent key={c.id} comment={c} onRate={handleRate(c.id)} />
          ))}
        </div>
      )}

      {review.comments.length === 0 && (
        <div className="text-center text-gray-500 py-8 bg-white rounded-lg border">
          {t('reviewDetail.noIssues')}
        </div>
      )}
    </div>
  );
}
