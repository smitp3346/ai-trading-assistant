import { memo } from 'react';
import type { MarketMetric } from '../lib/types';

interface MetricGridProps {
  metrics: MarketMetric[];
}

function formatValue(metric: MarketMetric) {
  const decimals = metric.label === 'USD/INR' || metric.label === 'DXY' ? 2 : 0;
  return `${metric.value.toFixed(decimals)}${metric.unit ? ` ${metric.unit}` : ''}`;
}

function MetricGridBase({ metrics }: MetricGridProps) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {metrics.map((metric) => (
        <article
          key={metric.label}
          className="rounded-sm border border-[#363c4e] bg-[#171b26] p-4 transition-colors hover:bg-[#1f2431]"
        >
          <div className="flex items-center justify-between">
            <p className="text-xs uppercase tracking-[0.22em] text-slate-500">{metric.label}</p>
            <span
              className={`rounded-sm px-2 py-1 text-[11px] font-medium uppercase tracking-[0.2em] ${
                metric.trend === 'up'
                  ? 'text-[#26a69a]'
                  : metric.trend === 'down'
                    ? 'text-[#ef5350]'
                    : 'text-slate-300'
              }`}
            >
              {metric.change_pct >= 0 ? '+' : ''}
              {metric.change_pct.toFixed(2)}%
            </span>
          </div>
          <div className="mt-3 flex items-end justify-between gap-4">
            <div>
              <p className="font-mono text-xl font-semibold text-slate-100">{formatValue(metric)}</p>
            </div>
            <div
              className={`h-3 w-3 rounded-full ${
                metric.trend === 'up'
                  ? 'bg-[#26a69a] shadow-[0_0_18px_rgba(38,166,154,0.65)]'
                  : metric.trend === 'down'
                    ? 'bg-[#ef5350] shadow-[0_0_18px_rgba(239,83,80,0.65)]'
                    : 'bg-slate-500'
              }`}
            />
          </div>
        </article>
      ))}
    </div>
  );
}

export const MetricGrid = memo(MetricGridBase);
