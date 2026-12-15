import { useEffect, useMemo, useState } from 'react';
import type { SentimentSnapshot } from '../lib/types';
import { authenticatedFetch } from '../lib/api';

const NEWS_API_URL = import.meta.env.VITE_API_BASE_URL
  ? `${import.meta.env.VITE_API_BASE_URL.replace(/\/$/, '')}/api/news-sentiment`
  : 'http://localhost:8000/api/news-sentiment';

const emptySentiment: SentimentSnapshot = {
  market_sentiment_index: 0,
  global_sentiment_index: 0,
  sector_sentiment_index: 0,
  shock_score: 0,
  headlines: [],
};

export function useNewsSentiment() {
  const [data, setData] = useState<SentimentSnapshot>(emptySentiment);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    const load = async () => {
      try {
        setError(null);
        const response = await authenticatedFetch(NEWS_API_URL, {
          signal: controller.signal,
        });

        if (!response.ok) {
          throw new Error(`News sentiment request failed: ${response.status}`);
        }

        const payload = (await response.json()) as SentimentSnapshot;
        if (!mounted) {
          return;
        }

        setData(payload);
        setLastUpdated(new Date().toISOString());
      } catch (err) {
        if (!mounted || controller.signal.aborted) {
          return;
        }
        setError(err instanceof Error ? err.message : 'Failed to load news sentiment');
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

  const headlines = useMemo(() => data.headlines ?? [], [data.headlines]);

  return {
    data,
    headlines,
    market_sentiment_index: data.market_sentiment_index,
    global_sentiment_index: data.global_sentiment_index,
    sector_sentiment_index: data.sector_sentiment_index,
    shock_score: data.shock_score,
    loading,
    error,
    lastUpdated,
  };
}
