export function PortfolioPage() {
  return (
    <section className="flex h-full min-h-0 flex-col rounded-sm border border-[#1a1a1a] bg-[#1A1B1E] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
      <div className="border-b border-[#1a1a1a] px-5 py-4">
        <p className="text-[11px] uppercase tracking-[0.35em] text-white">Portfolio</p>
        <h2 className="mt-1 text-2xl font-semibold text-white">Portfolio Overview</h2>
      </div>
      <div className="grid min-h-0 flex-1 gap-4 overflow-y-auto p-4 md:grid-cols-2">
        <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] p-4 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
          <p className="text-[11px] uppercase tracking-[0.25em] text-white/70">Net Value</p>
          <p className="mt-2 font-mono text-3xl text-[#26a69a]">₹12,48,230</p>
        </div>
        <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] p-4 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
          <p className="text-[11px] uppercase tracking-[0.25em] text-white/70">Day Change</p>
          <p className="mt-2 font-mono text-3xl text-[#26a69a]">+1.42%</p>
        </div>
        <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] p-4 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)] md:col-span-2">
          <p className="text-[11px] uppercase tracking-[0.25em] text-white/70">Holdings</p>
          <p className="mt-2 text-white">This page is ready for your live positions, allocations, and risk modules.</p>
        </div>
      </div>
    </section>
  );
}

