import { useEffect, useState } from 'react';

export function useLivePrice(symbol) {
  const [price, setPrice] = useState(null);
  const [error, setError] = useState(null);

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

        const data = await res.json();
        if (!mounted) return;
        setPrice(data);
      } catch (err) {
        if (!mounted || controller.signal.aborted) return;
        setError(err.message);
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