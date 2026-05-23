import { useTranslation } from 'react-i18next';
import type { ReviewComment as ReviewCommentType } from '../types';
import SeverityBadge from './SeverityBadge';

interface Props {
  comment: ReviewCommentType;
  onRate?: (rating: 'useful' | 'not_useful') => void;
}

export default function ReviewComment({ comment, onRate }: Props) {
  const { t } = useTranslation();

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4 mb-3">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <SeverityBadge severity={comment.severity} />
          <span className="text-xs text-gray-500">{comment.agent_name}</span>
        </div>
        {comment.file_path && (
          <span className="text-xs text-gray-400">
            {comment.file_path}
            {comment.line_start && `:${comment.line_start}`}
          </span>
        )}
      </div>

      <h4 className="font-semibold text-gray-900 mb-1">{comment.title}</h4>
      <p className="text-sm text-gray-700 whitespace-pre-wrap">{comment.body}</p>

      {comment.suggestion_code && (
        <pre className="mt-3 bg-gray-900 text-gray-100 text-sm rounded p-3 overflow-x-auto">
          <code>{comment.suggestion_code}</code>
        </pre>
      )}

      {onRate && (
        <div className="mt-3 flex items-center gap-2 border-t pt-3">
          <span className="text-xs text-gray-500">{t('reviewComment.helpful')}</span>
          <button
            onClick={() => onRate('useful')}
            className="text-xs px-2 py-1 rounded bg-green-100 text-green-700 hover:bg-green-200"
          >
            {t('reviewComment.useful')}
          </button>
          <button
            onClick={() => onRate('not_useful')}
            className="text-xs px-2 py-1 rounded bg-gray-100 text-gray-600 hover:bg-gray-200"
          >
            {t('reviewComment.notUseful')}
          </button>
        </div>
      )}
    </div>
  );
}
