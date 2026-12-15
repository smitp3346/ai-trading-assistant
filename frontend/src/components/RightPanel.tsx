import { memo } from 'react';
import { BrainCircuit, MessageSquareText, Newspaper, Sparkles } from 'lucide-react';

function RightPanelBase() {
  return (
    <aside className="flex h-full w-[350px] flex-col gap-4 border-l border-[#00d2ff]/20 bg-[#0A1326]/60 p-4 backdrop-blur-md">
      <section className="rounded-2xl border border-[#00d2ff]/20 bg-[#0A1326]/60 p-4 shadow-[0_0_15px_rgba(0,210,255,0.05)] backdrop-blur-md transition hover:scale-[1.01] hover:border-[#00d2ff]/50">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs uppercase tracking-[0.35em] text-[#00d2ff]">AI Market Sentiment</p>
            <h3 className="mt-1 text-lg font-semibold text-slate-100">Bullish / Score 72</h3>
          </div>
          <Sparkles className="text-[#00d2ff]" size={18} />
        </div>

        <div className="mt-6 flex items-center justify-center">
          <div className="relative h-44 w-44 rounded-full border border-[#00d2ff]/20">
            <div className="absolute inset-4 rounded-full border border-[#00d2ff]/10" />
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="text-center">
                <div className="text-5xl font-semibold text-[#00ff88] drop-shadow-[0_0_5px_rgba(0,255,136,0.4)]">72</div>
                <div className="mt-2 text-xs uppercase tracking-[0.3em] text-slate-500">Bullish</div>
              </div>
            </div>
            <div className="absolute inset-0 rounded-full border-4 border-transparent border-t-[#00ff88] border-r-[#00ff88] animate-spin" />
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-[#00d2ff]/20 bg-[#0A1326]/60 p-4 shadow-[0_0_15px_rgba(0,210,255,0.05)] backdrop-blur-md transition hover:scale-[1.01] hover:border-[#00d2ff]/50">
        <div className="mb-4 flex items-center gap-2">
          <MessageSquareText className="text-[#00d2ff]" size={18} />
          <p className="text-xs uppercase tracking-[0.35em] text-[#00d2ff]">AI Trading Assistant</p>
        </div>
        <div className="rounded-2xl border border-[#00d2ff]/20 bg-[#02050D]/70 p-4">
          <p className="text-sm leading-6 text-slate-300">
            <span className="text-[#00d2ff]">AI:</span> Momentum remains constructive. Liquidity is improving and the tape is favoring continuation
            patterns. Watch for breakout confirmation above resistance.
          </p>
        </div>
      </section>

      <section className="flex-1 rounded-2xl border border-[#00d2ff]/20 bg-[#0A1326]/60 p-4 shadow-[0_0_15px_rgba(0,210,255,0.05)] backdrop-blur-md transition hover:scale-[1.01] hover:border-[#00d2ff]/50">
        <div className="mb-4 flex items-center gap-2">
          <Newspaper className="text-[#00d2ff]" size={18} />
          <p className="text-xs uppercase tracking-[0.35em] text-[#00d2ff]">News & Insights</p>
        </div>
        <div className="space-y-3">
          {[
            'ETF inflows accelerate across major crypto products',
            'Macro data prints support risk-on sentiment',
            'Options positioning suggests upside follow-through',
          ].map((item) => (
            <div key={item} className="rounded-xl border border-[#00d2ff]/20 bg-[#02050D]/70 p-3 text-sm text-slate-300">
              {item}
            </div>
          ))}
        </div>
      </section>
    </aside>
  );
}

export const RightPanel = memo(RightPanelBase);
