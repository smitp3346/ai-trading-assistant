import { useId } from 'react';

interface SparklineProps {
  values: number[];
  stroke?: string;
}

export function Sparkline({ values, stroke = '#00FF88' }: SparklineProps) {
  if (!values.length) {
    return null;
  }

  const width = 320;
  const height = 120;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const gradientId = useId();

  const points = values
    .map((value, index) => {
      const x = (index / Math.max(1, values.length - 1)) * width;
      const y = height - ((value - min) / span) * height;
      return `${x},${y}`;
    })
    .join(' ');

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="h-32 w-full">
      <defs>
        <linearGradient id={gradientId} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor={stroke} stopOpacity="0.35" />
          <stop offset="100%" stopColor={stroke} stopOpacity="0" />
        </linearGradient>
      </defs>
      <polyline fill="none" stroke={stroke} strokeWidth="3" points={points} strokeLinejoin="round" strokeLinecap="round" />
      <polygon fill={`url(#${gradientId})`} points={`${points} ${width},${height} 0,${height}`} />
    </svg>
  );
}
