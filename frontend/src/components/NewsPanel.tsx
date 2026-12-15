import { memo } from 'react';
import type { NewsItem } from '../lib/types';

interface NewsPanelProps {
  headlines: NewsItem[];
  onSelectHeadline?: (item: NewsItem) => void;
}

function sentimentTone(value: number) {
  if (value > 0.25) return { dot: 'bg-[#26a69a]', text: 'text-[#26a69a]' };
  if (value < -0.1) return { dot: 'bg-[#ef5350]', text: 'text-[#ef5350]' };
  return { dot: 'bg-sky-400', text: 'text-sky-400' };
}

function NewsPanelBase({ headlines, onSelectHeadline }: NewsPanelProps) {
  return (
    <div className="space-y-2">
      {headlines.slice(0, 6).map((item) => {
        const tone = sentimentTone(item.sentiment);

        return (
          <button
            key={`${item.title}-${item.published_at}`}
            type="button"
            onClick={() => onSelectHeadline?.(item)}
            className="w-full rounded-sm border border-[#1a1a1a] bg-[#050505]/70 p-3 text-left transition hover:border-[#262626] hover:bg-[#050505]/90"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="truncate text-sm text-white">{item.title}</p>
                <p className="mt-1 text-[11px] uppercase tracking-[0.22em] text-white/65">
                  {item.source} | {item.category}
                </p>
              </div>
              <div className={`mt-1 h-2.5 w-2.5 flex-none rounded-full ${tone.dot}`} />
            </div>

            <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-[#111111]">
              <div
                className={`h-full rounded-full ${tone.dot}`}
                style={{ width: `${Math.max(8, Math.min(100, Math.round((item.sentiment + 1) * 50)))}%` }}
              />
            </div>

            <div className="mt-2 flex items-center justify-between">
              <span className={`font-mono text-[11px] uppercase tracking-[0.22em] ${tone.text}`}>
                {item.sentiment > 0.25 ? 'Positive' : item.sentiment < -0.1 ? 'Negative' : 'Neutral'}
              </span>
              <span className="text-[11px] uppercase tracking-[0.18em] text-white/55">
                {new Date(item.published_at).toLocaleTimeString('en-IN', {
                  hour: '2-digit',
                  minute: '2-digit',
                  hour12: true,
                })}
              </span>
            </div>
          </button>
        );
      })}
    </div>
  );
}

export const NewsPanel = memo(NewsPanelBase);
