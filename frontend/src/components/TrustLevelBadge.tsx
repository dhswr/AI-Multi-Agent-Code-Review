interface Props {
  trustLevel: 'newcomer' | 'active' | 'core';
}

const styles: Record<string, string> = {
  newcomer: 'bg-green-100 text-green-800',
  active: 'bg-blue-100 text-blue-800',
  core: 'bg-purple-100 text-purple-800',
};

const labels: Record<string, string> = {
  newcomer: 'Newcomer',
  active: 'Active',
  core: 'Core',
};

export default function TrustLevelBadge({ trustLevel }: Props) {
  return (
    <span className={`text-xs font-medium px-2 py-0.5 rounded ${styles[trustLevel]}`}>
      {labels[trustLevel]}
    </span>
  );
}
