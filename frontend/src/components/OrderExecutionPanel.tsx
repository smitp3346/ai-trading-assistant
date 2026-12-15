import { memo } from 'react';

const WRAP_FRAME = 'border border-[#1a1a1a] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]';
const INNER_FRAME = 'border border-[#1a1a1a] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]';

function OrderExecutionPanelBase() {
  return (
    <section className={`rounded-sm bg-[#050505] p-4 backdrop-blur-[10px] ${WRAP_FRAME}`}>
      <div className="flex items-center justify-between border-b border-[#1a1a1a] pb-3">
        <div>
          <p className="text-[11px] uppercase tracking-[0.35em] text-white">Execution</p>
          <h3 className="mt-1 text-base font-semibold text-white">Order Ticket</h3>
        </div>
        <span className={`rounded-sm bg-[#020202] px-2 py-1 text-[11px] uppercase tracking-[0.2em] text-white/70 ${INNER_FRAME}`}>
          SIM
        </span>
      </div>

      <div className="mt-4 grid gap-3">
        <div className={`rounded-sm bg-[#020202] px-3 py-3 ${INNER_FRAME}`}>
          <p className="text-[11px] uppercase tracking-[0.24em] text-white">Symbol</p>
          <p className="mt-1 font-mono text-sm text-white">NIFTY 50</p>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <button className="rounded-sm border border-[#26a69a]/40 bg-[#26a69a]/10 px-3 py-3 font-mono text-sm text-[#26a69a] transition hover:bg-[#26a69a]/20 shadow-[0_0_12px_rgba(38,166,154,0.08)]">
            Buy
          </button>
          <button className="rounded-sm border border-[#ef5350]/40 bg-[#ef5350]/10 px-3 py-3 font-mono text-sm text-[#ef5350] transition hover:bg-[#ef5350]/20 shadow-[0_0_12px_rgba(239,83,80,0.08)]">
            Sell
          </button>
        </div>
        <div className={`rounded-sm bg-[#020202] px-3 py-3 ${INNER_FRAME}`}>
          <div className="flex items-center justify-between text-[11px] uppercase tracking-[0.24em] text-white">
            <span>Quantity</span>
            <span className="font-mono text-white">25</span>
          </div>
          <div className="mt-3 h-1.5 rounded-full bg-[#111111]">
            <div className="h-1.5 w-2/3 rounded-full bg-[#26a69a]" />
          </div>
        </div>
      </div>
    </section>
  );
}

export const OrderExecutionPanel = memo(OrderExecutionPanelBase);
