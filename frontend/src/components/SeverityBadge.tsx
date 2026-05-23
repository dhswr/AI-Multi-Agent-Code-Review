import { useTranslation } from 'react-i18next';

interface Props {
  severity: 'blocker' | 'warning' | 'suggestion';
}

const styles: Record<string, string> = {
  blocker: 'bg-red-100 text-red-800 border-red-300',
  warning: 'bg-yellow-100 text-yellow-800 border-yellow-300',
  suggestion: 'bg-blue-100 text-blue-800 border-blue-300',
};

export default function SeverityBadge({ severity }: Props) {
  const { t } = useTranslation();

  return (
    <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${styles[severity]}`}>
      {t(`severity.${severity}`)}
    </span>
  );
}
