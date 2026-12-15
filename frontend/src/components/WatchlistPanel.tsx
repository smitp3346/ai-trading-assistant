import { memo, useMemo, useState } from 'react';
import type { MarketSummaryItem } from '../hooks/useMarketSummary';

const PANEL_FRAME = 'border border-[#1a1a1a] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]';
const CARD_FRAME = 'border border-[#1a1a1a] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]';

interface WatchlistPanelProps {
  items: MarketSummaryItem[];
  selectedTicker: string;
  onSelectTicker: (ticker: string) => void;
  onAddTicker: (ticker: string) => void;
}

function formatValue(value: number | null | undefined) {
  if (value == null || Number.isNaN(Number(value))) {
    return '--';
  }
  return Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

function formatPct(value: number | null | undefined) {
  if (value == null || Number.isNaN(Number(value))) {
    return '0.00%';
  }
  const formatted = Number(value).toFixed(2);
  return `${Number(value) >= 0 ? '+' : ''}${formatted}%`;
}

function getTone(item: MarketSummaryItem) {
  const open = item.open ?? item.close;
  const price = item.close ?? open ?? 0;
  const bullish = open == null ? true : price >= open;
  return bullish
    ? {
        border: 'border-[#26a69a]/60 shadow-[0_0_18px_rgba(38,166,154,0.16)]',
        accent: 'text-[#26a69a]',
        dot: 'bg-[#26a69a] shadow-[0_0_12px_rgba(38,166,154,0.55)]',
      }
    : {
        border: 'border-[#ef5350]/60 shadow-[0_0_18px_rgba(239,83,80,0.16)]',
        accent: 'text-[#ef5350]',
        dot: 'bg-[#ef5350] shadow-[0_0_12px_rgba(239,83,80,0.55)]',
      };
}

function WatchlistPanelBase({ items, selectedTicker, onSelectTicker, onAddTicker }: WatchlistPanelProps) {
  const [tickerInput, setTickerInput] = useState('');

  const normalizedItems = useMemo(
    () =>
      items.map((item) => ({
        ...item,
        symbol: item.symbol.trim().toUpperCase(),
      })),
    [items],
  );

  const submitTicker = () => {
    const next = tickerInput.trim().toUpperCase();
    if (!next) return;
    onAddTicker(next);
    onSelectTicker(next);
    setTickerInput('');
  };

  return (
    <aside className={`flex h-full flex-col bg-[#050505] ${PANEL_FRAME}`}>
      <div className="border-b border-[#1a1a1a] px-4 py-4">
        <p className="text-[11px] uppercase tracking-[0.35em] text-white">Watchlist</p>
        <h2 className="mt-2 text-lg font-semibold text-white">Indices & Stocks</h2>

        <div className={`mt-4 flex gap-2 rounded-sm bg-[#020202]/80 p-2 ${CARD_FRAME}`}>
          <input
            value={tickerInput}
            onChange={(event) => setTickerInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault();
                submitTicker();
              }
            }}
            placeholder="Add stock e.g. RELIANCE"
            className="min-w-0 flex-1 rounded-sm border border-[#1a1a1a] bg-[#050505]/90 px-3 py-2 font-mono text-sm text-white outline-none placeholder:text-white/35 focus:border-[#262626]"
          />
          <button
            type="button"
            onClick={submitTicker}
            className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-3 py-2 font-mono text-xs uppercase tracking-[0.25em] text-white transition hover:border-[#262626] hover:bg-[#0a0a0a]"
          >
            Add
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-3">
        <div className="space-y-2">
          {normalizedItems.map((item, index) => {
            const tone = getTone(item);
            const pct = item.percentageChange ?? ((item.close != null && item.open ? ((item.close - item.open) / item.open) * 100 : 0) as number);
            const current = item.close ?? item.open ?? null;

            return (
              <article
                key={`${item.symbol}-${index}`}
                role="button"
                tabIndex={0}
                onClick={() => onSelectTicker(item.symbol)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    onSelectTicker(item.symbol);
                  }
                }}
                className={[
                  'cursor-pointer rounded-sm px-3 py-3 transition-all hover:scale-[1.01] hover:bg-[#0b0e14]',
                  CARD_FRAME,
                  selectedTicker === item.symbol
                    ? 'border-[#26a69a]/60 bg-[#0b0b0b]/90 shadow-[0_0_0_1px_rgba(38,166,154,0.20)]'
                    : `bg-[#050505]/80 ${tone.border}`,
                ].join(' ')}
              >
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <p className="text-xs uppercase tracking-[0.2em] text-white">{item.symbol}</p>
                    <p className={`mt-1 font-mono text-base font-semibold ${tone.accent}`}>{formatValue(current)}</p>
                    <p className={`mt-1 text-[11px] uppercase tracking-[0.18em] ${tone.accent}`}>{formatPct(pct)}</p>
                  </div>
                  <span className={`h-2.5 w-2.5 rounded-full ${tone.dot}`} />
                </div>

                <div className="mt-3 grid grid-cols-2 gap-2 text-[11px] uppercase tracking-[0.2em] text-slate-500">
                  <div className={`rounded-sm bg-[#020202] px-2 py-2 ${CARD_FRAME}`}>
                    <span className="text-white">Open</span> <span className="ml-1 font-mono text-white">{formatValue(item.open ?? null)}</span>
                  </div>
                  <div className={`rounded-sm bg-[#020202] px-2 py-2 ${CARD_FRAME}`}>
                    <span className="text-white">High</span> <span className="ml-1 font-mono text-[#26a69a]">{formatValue(item.dayHigh ?? null)}</span>
                  </div>
                  <div className={`rounded-sm bg-[#020202] px-2 py-2 ${CARD_FRAME}`}>
                    <span className="text-white">Low</span> <span className="ml-1 font-mono text-[#ef5350]">{formatValue(item.dayLow ?? null)}</span>
                  </div>
                  <div className={`rounded-sm bg-[#020202] px-2 py-2 ${CARD_FRAME}`}>
                    <span className="text-white">Status</span> <span className="ml-1 font-mono text-white/80">{item.status ?? 'live'}</span>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </aside>
  );
}

export const WatchlistPanel = memo(WatchlistPanelBase);
