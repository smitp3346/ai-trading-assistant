import { memo } from 'react';

function tone(value: number) {
  return value >= 0 ? 'text-[#26a69a]' : 'text-[#ef5350]';
}

interface TerminalStatsProps {
  marketScore: number;
  newsScore: number;
  forexScore: number;
  risk: string;
  confidence: number;
  direction: string;
}

function TerminalStatsBase({ marketScore, newsScore, forexScore, risk, confidence, direction }: TerminalStatsProps) {
  return (
    <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
      <article className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-4 py-3 backdrop-blur-[10px] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <p className="text-[11px] uppercase tracking-[0.24em] text-white">Market Score</p>
        <p className={`mt-2 font-mono text-xl ${tone(marketScore)}`}>{marketScore.toFixed(3)}</p>
      </article>
      <article className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-4 py-3 backdrop-blur-[10px] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <p className="text-[11px] uppercase tracking-[0.24em] text-white">News Score</p>
        <p className={`mt-2 font-mono text-xl ${tone(newsScore)}`}>{newsScore.toFixed(3)}</p>
      </article>
      <article className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-4 py-3 backdrop-blur-[10px] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <p className="text-[11px] uppercase tracking-[0.24em] text-white">Forex Score</p>
        <p className={`mt-2 font-mono text-xl ${tone(forexScore)}`}>{forexScore.toFixed(3)}</p>
      </article>
      <article className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-4 py-3 backdrop-blur-[10px] sm:col-span-2 xl:col-span-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.24em] text-white">Signal</p>
            <p className="mt-2 font-mono text-lg text-white">{direction}</p>
          </div>
          <div className="text-right">
            <p className="text-[11px] uppercase tracking-[0.24em] text-white">Confidence / Risk</p>
            <p className="mt-2 font-mono text-lg text-white">
              <span className={tone(confidence)}>{confidence}%</span> <span className="text-white/35">|</span> <span className="text-white">{risk}</span>
            </p>
          </div>
        </div>
      </article>
    </section>
  );
}

export const TerminalStats = memo(TerminalStatsBase);
