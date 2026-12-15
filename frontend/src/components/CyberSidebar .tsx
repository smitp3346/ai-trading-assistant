import { memo } from 'react';
import { ChevronUp, Grid2X2, LucideIcon, Sparkles, Wallet, BarChart3, BellRing, Settings2 } from 'lucide-react';
import { cyberMenu } from '../data/mockCyberData';

const navIcons: Record<string, LucideIcon> = {
  Dashboard: Grid2X2,
  Market: BarChart3,
  'AI Assistant': Sparkles,
  Portfolio: Wallet,
  Analytics: ChevronUp,
  Orders: BellRing,
  Alerts: Settings2,
};

function CyberSidebarBase() {
  return (
    <aside className="flex h-full w-[290px] flex-col border-r border-[#00d2ff]/20 bg-[#0A1326]/60 backdrop-blur-md">
      <div className="border-b border-[#00d2ff]/20 px-6 py-6">
        <div className="text-xs uppercase tracking-[0.45em] text-[#00d2ff]">Cyber Finance</div>
        <h1 className="mt-2 text-2xl font-semibold text-slate-100">Neon Glass Terminal</h1>
        <p className="mt-2 text-sm text-slate-400">Premium AI trading command center</p>
      </div>

      <nav className="flex-1 px-4 py-5">
        <div className="space-y-2">
          {cyberMenu.map((item) => {
            const Icon = navIcons[item.label] ?? Grid2X2;
            return (
              <button
                key={item.label}
                className={`group flex w-full items-center gap-3 rounded-2xl border px-4 py-3 text-left transition hover:scale-[1.01] hover:border-[#00d2ff]/50 ${
                  item.active
                    ? 'border-[#00d2ff]/50 bg-[#0A1326]/80 text-[#00d2ff] shadow-[0_0_16px_rgba(0,210,255,0.18)]'
                    : 'border-transparent bg-transparent text-slate-300'
                }`}
              >
                <Icon size={18} className={item.active ? 'text-[#00d2ff]' : 'text-slate-500 group-hover:text-[#00d2ff]'} />
                <span className="text-sm font-medium">{item.label}</span>
              </button>
            );
          })}
        </div>
      </nav>

      <div className="p-4">
        <div className="rounded-2xl border border-[#00d2ff]/20 bg-[#0A1326]/60 p-4 shadow-[0_0_15px_rgba(0,210,255,0.05)] backdrop-blur-md transition hover:scale-[1.01] hover:border-[#00d2ff]/50">
          <p className="text-xs uppercase tracking-[0.3em] text-[#00d2ff]">Upgrade to Pro</p>
          <p className="mt-2 text-sm text-slate-300">Unlock advanced AI signals, custom alerts, and deeper market intelligence.</p>
          <button className="mt-4 w-full rounded-xl border border-[#00d2ff]/30 bg-[#00d2ff]/10 px-4 py-2 text-sm text-[#00d2ff] transition hover:bg-[#00d2ff]/20">
            Go Pro
          </button>
        </div>
      </div>
    </aside>
  );
}

export const CyberSidebar = memo(CyberSidebarBase);

