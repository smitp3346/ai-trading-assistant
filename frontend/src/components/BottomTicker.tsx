import { memo } from 'react';

const tickerItems = [
  'BTC 61,842.21 +2.14%',
  'ETH 3,412.08 +1.22%',
  'BNB 582.44 -0.32%',
  'NIFTY 24,801.55 +0.84%',
  'DXY 104.18 -0.26%',
  'GOLD 2,341.20 +0.18%',
];

function BottomTickerBase() {
  return (
    <div className="absolute bottom-0 left-0 right-0 z-30 border-t border-[#00d2ff]/20 bg-[#02050D]/95 backdrop-blur-md">
      <div className="flex overflow-hidden">
        <div className="flex min-w-max animate-[ticker_24s_linear_infinite] items-center gap-10 px-4 py-3 font-mono text-sm">
          {tickerItems.concat(tickerItems).map((item, index) => (
            <span key={`${item}-${index}`} className="whitespace-nowrap text-slate-300">
              <span className={item.includes('-') ? 'text-[#ff3366] animate-pulse' : 'text-[#00ff88] animate-pulse'}>
                {item}
              </span>
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

export const BottomTicker = memo(BottomTickerBase);

