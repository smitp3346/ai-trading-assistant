import { useMemo } from 'react';
import { Loader2 } from 'lucide-react';
import { useLiveNews } from '../hooks/useLiveNews';
import type { LiveNewsItem } from '../lib/types';

function SentimentIcon({ score }: { score: number }) {
  const tone = score > 0.1 ? '#26a69a' : score < -0.1 ? '#ef5350' : '#facc15';

  return (
    <div
      className="flex h-11 w-11 items-center justify-center rounded-[8px] border border-[#1a1a1a] bg-[#121212] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)] animate-pulse"
      aria-hidden="true"
    >
      {score > 0.1 ? (
        <svg viewBox="0 0 24 24" className="h-7 w-7">
          <circle cx="12" cy="12" r="9" fill="none" stroke={tone} strokeWidth="1.8" />
          <circle cx="9" cy="10" r="1.2" fill={tone} />
          <circle cx="15" cy="10" r="1.2" fill={tone} />
          <path d="M8 14.5c1.2 1.6 2.8 2.4 4 2.4s2.8-.8 4-2.4" fill="none" stroke={tone} strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      ) : score < -0.1 ? (
        <svg viewBox="0 0 24 24" className="h-7 w-7">
          <circle cx="12" cy="12" r="9" fill="none" stroke={tone} strokeWidth="1.8" />
          <circle cx="9" cy="10" r="1.2" fill={tone} />
          <circle cx="15" cy="10" r="1.2" fill={tone} />
          <path d="M8 17c1.2-1.4 2.8-2.1 4-2.1s2.8.7 4 2.1" fill="none" stroke={tone} strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      ) : (
        <svg viewBox="0 0 24 24" className="h-7 w-7">
          <circle cx="12" cy="12" r="9" fill="none" stroke={tone} strokeWidth="1.8" />
          <circle cx="9" cy="10" r="1.2" fill={tone} />
          <circle cx="15" cy="10" r="1.2" fill={tone} />
          <path d="M8 15h8" fill="none" stroke={tone} strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      )}
    </div>
  );
}

function formatTime(timestamp: string) {
  try {
    return new Date(timestamp).toLocaleTimeString('en-IN', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
      timeZone: 'Asia/Kolkata',
    });
  } catch {
    return timestamp;
  }
}

function NewsRow({ item }: { item: LiveNewsItem }) {
  return (
    <div className="grid grid-cols-[auto_minmax(0,1fr)] gap-4 rounded-sm border border-[#1a1a1a] bg-[#1A1B1E] p-4 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
      <SentimentIcon score={item.sentiment_score} />

      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-[11px] uppercase tracking-[0.3em] text-white/70">{formatTime(item.timestamp)}</span>
          <span className="text-[11px] uppercase tracking-[0.3em] text-white/70">{item.source}</span>
          <span
            className={`font-mono text-sm ${
              item.sentiment_score > 0.1 ? 'text-[#26a69a]' : item.sentiment_score < -0.1 ? 'text-[#ef5350]' : 'text-[#facc15]'
            }`}
          >
            {item.sentiment_score.toFixed(3)}
          </span>
        </div>
        <p className="mt-2 text-base leading-7 text-white">{item.headline}</p>
      </div>
    </div>
  );
}

export function LiveNewsPage() {
  const { data, loading, error, lastUpdated } = useLiveNews();
  const counts = useMemo(
    () => ({
      total: data.length,
      positive: data.filter((item) => item.sentiment_score > 0.1).length,
      neutral: data.filter((item) => item.sentiment_score >= -0.1 && item.sentiment_score <= 0.1).length,
      negative: data.filter((item) => item.sentiment_score < -0.1).length,
    }),
    [data],
  );

  return (
    <section className="flex h-full min-h-0 flex-col rounded-sm border border-[#1a1a1a] bg-[#1A1B1E] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
      <div className="border-b border-[#1a1a1a] px-5 py-4">
        <p className="text-[11px] uppercase tracking-[0.35em] text-white">News</p>
        <div className="mt-1 flex flex-wrap items-end justify-between gap-3">
          <h2 className="text-2xl font-semibold text-white">Live News Sentiment</h2>
          <div className="flex flex-wrap gap-3 text-[11px] uppercase tracking-[0.22em] text-white/70">
            <span>Total {counts.total}</span>
            <span className="text-[#26a69a]">Positive {counts.positive}</span>
            <span className="text-[#facc15]">Neutral {counts.neutral}</span>
            <span className="text-[#ef5350]">Negative {counts.negative}</span>
          </div>
        </div>
        <div className="mt-3 flex items-center justify-between text-[11px] uppercase tracking-[0.22em] text-white/55">
          <span>{loading ? 'Refreshing live feed' : 'Live feed ready'}</span>
          <span>{lastUpdated ? `Updated ${formatTime(lastUpdated)}` : 'Updating'}</span>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto p-4">
        {error ? (
          <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] p-4 text-sm text-[#ef5350]">
            {error}
          </div>
        ) : null}

        {loading && data.length === 0 ? (
          <div className="flex h-full items-center justify-center py-20 text-white/70">
            <Loader2 className="mr-3 h-5 w-5 animate-spin" />
            Loading live news...
          </div>
        ) : null}

        <div className="space-y-3">
          {data.map((item) => (
            <NewsRow key={item.id} item={item} />
          ))}
        </div>
      </div>
    </section>
  );
}

