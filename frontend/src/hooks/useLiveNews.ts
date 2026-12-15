import { useEffect, useState } from 'react';
import { fetchLiveNews } from '../lib/api';
import type { LiveNewsItem } from '../lib/types';

export function useLiveNews() {
  const [data, setData] = useState<LiveNewsItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    const load = async () => {
      try {
        setError(null);
        const payload = await fetchLiveNews();
        if (!mounted || controller.signal.aborted) return;
        setData(Array.isArray(payload) ? payload : []);
        setLastUpdated(new Date().toISOString());
      } catch (err) {
        if (!mounted || controller.signal.aborted) return;
        setError(err instanceof Error ? err.message : 'Failed to load live news');
      } finally {
        if (mounted) setLoading(false);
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
