import { memo } from 'react';
import { Bell, Search, UserCircle2 } from 'lucide-react';
import { tickerAssets } from '../data/mockCyberData';

function CyberTopHeaderBase() {
  return (
    <header className="space-y-4">
      <div className="flex items-center gap-3 overflow-hidden rounded-2xl border border-[#00d2ff]/20 bg-[#0A1326]/60 px-4 py-2 backdrop-blur-md">
        <div className="flex min-w-max items-center gap-8 whitespace-nowrap font-mono text-sm">
          {tickerAssets.map((item) => (
            <span key={item.symbol} className="flex items-center gap-2">
              <span className="text-[#00d2ff]">{item.symbol}</span>
              <span className="text-slate-200">{item.price}</span>
              <span className={`animate-pulse ${item.change.startsWith('+') ? 'text-[#00ff88]' : 'text-[#ff3366]'}`}>{item.change}</span>
            </span>
          ))}
        </div>
      </div>

      <div className="flex flex-col gap-3 rounded-2xl border border-[#00d2ff]/20 bg-[#0A1326]/60 px-4 py-4 backdrop-blur-md lg:flex-row lg:items-center lg:justify-between">
        <div className="relative w-full max-w-xl">
          <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={18} />
          <input
            type="text"
            placeholder="Search assets, tokens, pairs..."
            className="w-full rounded-xl border border-[#00d2ff]/20 bg-[#02050D]/70 py-3 pl-10 pr-4 text-sm text-slate-300 outline-none transition focus:border-[#00d2ff]/50"
          />
        </div>

        <div className="flex items-center gap-3">
          <button className="rounded-xl border border-[#00d2ff]/20 bg-[#02050D]/70 p-3 text-slate-300 transition hover:border-[#00d2ff]/50 hover:text-[#00d2ff]">
            <Bell size={18} />
          </button>
          <div className="flex items-center gap-3 rounded-xl border border-[#00d2ff]/20 bg-[#02050D]/70 px-3 py-2">
            <UserCircle2 className="text-[#00d2ff]" size={24} />
            <div className="text-right">
              <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Welcome back</p>
              <p className="text-sm text-slate-200">Alpha Trader</p>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}

export const CyberTopHeader = memo(CyberTopHeaderBase);

