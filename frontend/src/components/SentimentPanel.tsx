import { memo } from 'react';
import type { SentimentSnapshot } from '../lib/types';
import { useNewsSentiment } from '../hooks/useNewsSentiment';

const WRAP_FRAME = 'border border-[#1a1a1a] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]';
const INNER_FRAME = 'border border-[#1a1a1a] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]';

interface SentimentPanelProps {
  sentiment?: SentimentSnapshot;
}

function SentimentPanelBase({ sentiment }: SentimentPanelProps) {
  const live = useNewsSentiment();
  const current = live.data.headlines.length ? live.data : sentiment;
  const rows = [
    { label: 'Market', value: current?.market_sentiment_index ?? live.market_sentiment_index },
    { label: 'Sector', value: current?.sector_sentiment_index ?? live.sector_sentiment_index },
    { label: 'Shock', value: current?.shock_score ?? live.shock_score },
  ];

  return (
    <section className={`rounded-sm bg-[#020202] p-4 backdrop-blur-[10px] ${WRAP_FRAME}`}>
      <div className="border-b border-[#1a1a1a] pb-3">
        <p className="text-[11px] uppercase tracking-[0.35em] text-white">Sentiment</p>
        <h3 className="mt-1 text-base font-semibold text-white">Live RSS Read</h3>
      </div>

      <div className="mt-4 space-y-3">
        {rows.map((row) => (
          <div key={row.label} className={`rounded-sm bg-[#050505] px-3 py-3 ${INNER_FRAME}`}>
            <div className="flex items-center justify-between">
              <span className="text-[11px] uppercase tracking-[0.22em] text-white">{row.label}</span>
              <span className="font-mono text-sm text-white">
                {row.value.toFixed(3)}
              </span>
            </div>
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[#111111]">
              <div
                className={`h-full rounded-full ${row.value >= 0 ? 'bg-[#26a69a]' : 'bg-[#ef5350]'}`}
                style={{ width: `${Math.min(100, Math.abs(row.value) * 100)}%` }}
              />
            </div>
          </div>
        ))}
        <div className={`rounded-sm bg-[#050505] px-3 py-3 ${INNER_FRAME}`}>
          <div className="flex items-center justify-between">
            <span className="text-[11px] uppercase tracking-[0.22em] text-white">Global</span>
            <span className="font-mono text-sm text-white">
              {(current?.global_sentiment_index ?? live.global_sentiment_index).toFixed(3)}
            </span>
          </div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[#111111]">
            <div
              className={`h-full rounded-full ${
                (current?.global_sentiment_index ?? live.global_sentiment_index) >= 0 ? 'bg-[#26a69a]' : 'bg-[#ef5350]'
              }`}
              style={{ width: `${Math.min(100, Math.abs(current?.global_sentiment_index ?? live.global_sentiment_index) * 100)}%` }}
            />
          </div>
        </div>
      </div>
    </section>
  );
}

export const SentimentPanel = memo(SentimentPanelBase);
