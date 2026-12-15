import { memo, useMemo } from 'react';
import type { MarketSnapshot } from '../lib/types';
import { Sparkline } from './Sparkline';

interface ChartWorkspaceProps {
  market: MarketSnapshot;
}

function ChartWorkspaceBase({ market }: ChartWorkspaceProps) {
  const candles = market.candles;
  const closes = useMemo(() => candles.map((candle) => candle.close), [candles]);
  const latest = candles[candles.length - 1];
  const first = candles[0];
  const trend = latest && first ? ((latest.close - first.close) / first.close) * 100 : 0;

  const stats = useMemo(() => {
    if (!latest) return { high: 0, low: 0, avgVolume: 0 };
    const high = Math.max(...candles.map((candle) => candle.high));
    const low = Math.min(...candles.map((candle) => candle.low));
    const avgVolume = Math.round(candles.reduce((sum, candle) => sum + candle.volume, 0) / Math.max(1, candles.length));
    return { high, low, avgVolume };
  }, [candles, latest]);

  return (
    <section className="flex h-full min-h-0 flex-col border border-[#363c4e] bg-[#171b26]/90 backdrop-blur-[10px]">
      <div className="border-b border-[#363c4e] px-5 py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[11px] uppercase tracking-[0.35em] text-slate-500">Market Terminal</p>
            <h2 className="mt-1 text-xl font-semibold text-slate-100">NIFTY Pre-Market Chart</h2>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <span className="rounded-sm border border-[#363c4e] bg-[#0b0e14]/60 px-3 py-1 font-mono text-slate-200">
              {market.source}
            </span>
            <span className={`rounded-sm px-3 py-1 font-mono ${trend >= 0 ? 'text-[#26a69a]' : 'text-[#ef5350]'}`}>
              {trend >= 0 ? '+' : ''}
              {trend.toFixed(2)}%
            </span>
          </div>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-4 p-5">
        <div className="min-h-[520px] flex-1 resize overflow-auto rounded-sm border border-[#363c4e] bg-[#0b0e14]/70 p-4">
          <div className="mb-3 flex items-center justify-between text-xs uppercase tracking-[0.28em] text-slate-500">
            <span>Resizable chart canvas</span>
            <span className="font-mono text-slate-400">{latest ? latest.close.toFixed(2) : '--'}</span>
          </div>
          <Sparkline values={closes} stroke="#26a69a" />
          <div className="mt-4 grid gap-3 md:grid-cols-3">
            <div className="rounded-sm border border-[#363c4e] bg-[#171b26] px-3 py-3">
              <p className="text-[11px] uppercase tracking-[0.24em] text-slate-500">Session High</p>
              <p className="mt-2 font-mono text-base text-slate-100">{stats.high.toFixed(2)}</p>
            </div>
            <div className="rounded-sm border border-[#363c4e] bg-[#171b26] px-3 py-3">
              <p className="text-[11px] uppercase tracking-[0.24em] text-slate-500">Session Low</p>
              <p className="mt-2 font-mono text-base text-slate-100">{stats.low.toFixed(2)}</p>
            </div>
            <div className="rounded-sm border border-[#363c4e] bg-[#171b26] px-3 py-3">
              <p className="text-[11px] uppercase tracking-[0.24em] text-slate-500">Avg Volume</p>
              <p className="mt-2 font-mono text-base text-slate-100">{stats.avgVolume.toLocaleString('en-IN')}</p>
            </div>
          </div>
        </div>

        <div className="grid gap-3 xl:grid-cols-3">
          <div className="rounded-sm border border-[#363c4e] bg-[#0b0e14]/60 px-4 py-3">
            <p className="text-[11px] uppercase tracking-[0.24em] text-slate-500">Open</p>
            <p className="mt-1 font-mono text-lg text-slate-100">{first ? first.open.toFixed(2) : '--'}</p>
          </div>
          <div className="rounded-sm border border-[#363c4e] bg-[#0b0e14]/60 px-4 py-3">
            <p className="text-[11px] uppercase tracking-[0.24em] text-slate-500">Close</p>
            <p className="mt-1 font-mono text-lg text-slate-100">{latest ? latest.close.toFixed(2) : '--'}</p>
          </div>
          <div className="rounded-sm border border-[#363c4e] bg-[#0b0e14]/60 px-4 py-3">
            <p className="text-[11px] uppercase tracking-[0.24em] text-slate-500">Gap</p>
            <p className={`mt-1 font-mono text-lg ${trend >= 0 ? 'text-[#26a69a]' : 'text-[#ef5350]'}`}>
              {trend >= 0 ? '+' : ''}
              {trend.toFixed(2)}%
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}

export const ChartWorkspace = memo(ChartWorkspaceBase);