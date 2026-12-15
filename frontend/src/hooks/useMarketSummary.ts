import { useEffect, useState } from 'react';
import { authenticatedFetch } from '../lib/api';

export interface MarketSummaryItem {
  symbol: string;
  ticker: string;
  close: number | null;
  open?: number | null;
  dayLow?: number | null;
  dayHigh?: number | null;
  percentageChange?: number | null;
  status?: string;
  source?: string;
  timestamp: string | null;
  error?: string;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';
const MARKET_SUMMARY_URL = `${API_BASE_URL.replace(/\/$/, '')}/api/market-summary`;
export function useMarketSummary() {
  const [data, setData] = useState<MarketSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    const load = async () => {
      try {
        setError(null);
        const response = await authenticatedFetch(MARKET_SUMMARY_URL, {
          signal: controller.signal,
        });

        if (!response.ok) {
          throw new Error(`Market summary request failed: ${response.status}`);
        }

        const payload = (await response.json()) as MarketSummaryItem[];
        if (!mounted || controller.signal.aborted) {
          return;
        }

        setData(Array.isArray(payload) ? payload : []);
        setLastUpdated(new Date().toISOString());
      } catch (err: unknown) {
        if (!mounted || controller.signal.aborted) {
          return;
        }
        setError(err instanceof Error ? err.message : 'Failed to load market summary');
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    };

    void load();

    return () => {
      mounted = false;
      controller.abort();
    };
  }, []);

  return {
    data,
    loading,
    error,
    lastUpdated,
  };
}
