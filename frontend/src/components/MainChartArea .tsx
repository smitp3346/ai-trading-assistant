import { memo } from 'react';

function MainChartAreaBase() {
  return (
    <section className="rounded-2xl border border-[#00d2ff]/20 bg-[#0A1326]/60 p-4 shadow-[0_0_15px_rgba(0,210,255,0.05)] backdrop-blur-md">
      <div className="flex h-80 items-center justify-center rounded-2xl border border-[#00d2ff]/20 bg-[#02050D]/70 text-center">
        <div>
          <p className="text-xs uppercase tracking-[0.35em] text-[#00d2ff]">Chart Surface</p>
          <h2 className="mt-2 text-xl font-semibold text-slate-100">MainChartArea</h2>
          <p className="mt-2 font-mono text-sm text-slate-400">
            This file was broken, so it has been replaced with a valid placeholder component.
          </p>
        </div>
      </div>
    </section>
  );
}

export const MainChartArea = memo(MainChartAreaBase);
