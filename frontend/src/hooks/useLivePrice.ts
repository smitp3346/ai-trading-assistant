import { useEffect, useState } from 'react';

export interface LivePricePayload {
  symbol: string;
  ticker: string;
  close: number | string;
  timestamp: string;
}

export function useLivePrice(symbol: string) {
  const [price, setPrice] = useState<LivePricePayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    const fetchPrice = async () => {
      try {
        setError(null);
        const res = await fetch(`http://localhost:8000/api/live-price/${symbol}`, {
          signal: controller.signal,
        });

        if (!res.ok) {
          throw new Error(`Request failed (${res.status})`);
        }

        const data = (await res.json()) as LivePricePayload;
        if (!mounted) return;
        setPrice(data);
      } catch (err: unknown) {
        if (!mounted || controller.signal.aborted) return;
        setError(err instanceof Error ? err.message : 'Failed to load live price');
      }
    };

    fetchPrice();
    const interval = window.setInterval(fetchPrice, 10000);

    return () => {
      mounted = false;
      controller.abort();
      window.clearInterval(interval);
    };
  }, [symbol]);

  return { price, error };
}
