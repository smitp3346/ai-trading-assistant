import { memo } from 'react';
import type { NewsItem } from '../lib/types';
import { useNewsSentiment } from '../hooks/useNewsSentiment';

interface TerminalTickerProps {
  headlines?: NewsItem[];
}

function TerminalTickerBase({ headlines }: TerminalTickerProps) {
  const live = useNewsSentiment();
  const items = (live.headlines.length ? live.headlines : headlines ?? []).slice(0, 8);

  const renderSignedText = (text: string) =>
    text.split(/([+-]?\d+(?:\.\d+)?%?)/g).map((chunk, index) => {
      if (!chunk) return null;
      if (/^[+-]?\d+(?:\.\d+)?%?$/.test(chunk)) {
        const isPositive = !chunk.startsWith('-');
        return (
          <span key={`${chunk}-${index}`} className={isPositive ? 'text-[#26a69a]' : 'text-[#ef5350]'}>
            {chunk}
          </span>
        );
      }
      return (
        <span key={`${chunk}-${index}`} className="text-white">
          {chunk}
        </span>
      );
    });

  return (
    <section className="col-span-3 border-t border-[#1a1a1a] bg-[#050505] backdrop-blur-[10px] shadow-[inset_0_1px_0_rgba(255,255,255,0.03)]">
      <div className="flex h-14 items-center overflow-hidden">
        <div className="flex min-w-max animate-[ticker_30s_linear_infinite] items-center gap-8 px-4 font-mono text-sm">
          <span className="whitespace-nowrap text-[11px] uppercase tracking-[0.35em] text-white/80">
            STOCK MARKET NEWS
          </span>
          {items.map((item) => (
            <span key={`${item.title}-${item.published_at}`} className="flex items-center gap-3 whitespace-nowrap">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  item.sentiment > 0.25 ? 'bg-[#26a69a]' : item.sentiment < -0.1 ? 'bg-[#ef5350]' : 'bg-sky-400'
                }`}
              />
              <span className="text-white/70">{item.source.toUpperCase()}</span>
              <span>{renderSignedText(item.title)}</span>
            </span>
          ))}
          {items.map((item) => (
            <span key={`dup-${item.title}-${item.published_at}`} className="flex items-center gap-3 whitespace-nowrap">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  item.sentiment > 0.25 ? 'bg-[#26a69a]' : item.sentiment < -0.1 ? 'bg-[#ef5350]' : 'bg-sky-400'
                }`}
              />
              <span className="text-white/70">{item.source.toUpperCase()}</span>
              <span>{renderSignedText(item.title)}</span>
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}

export const TerminalTicker = memo(TerminalTickerBase);
