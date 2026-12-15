import { useEffect, useMemo, useRef, useState } from 'react';
import { ArrowLeft, ArrowUpRight, BriefcaseBusiness, Clock3, ExternalLink, Newspaper, X } from 'lucide-react';
import { NewsPanel } from './components/NewsPanel';
import { OrderExecutionPanel } from './components/OrderExecutionPanel';
import { SentimentPanel } from './components/SentimentPanel';
import { TerminalStats } from './components/TerminalStats';
import { TerminalTicker } from './components/TerminalTicker';
import { TradingChart, type CandleDataPoint } from './components/TradingChart';
import { WatchlistPanel } from './components/WatchlistPanel';
import { authenticatedFetch, fetchDashboard } from './lib/api';
import type { DashboardSnapshot, NewsItem } from './lib/types';
import type { MarketSummaryItem } from './hooks/useMarketSummary';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { LiveNewsPage } from './pages/LiveNewsPage';
import { PortfolioPage } from './pages/PortfolioPage';
import { PredictionView } from './pages/PredictionPage';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';
const WS_BASE_URL = API_BASE_URL.replace(/^http/, 'ws');

const initialState: DashboardSnapshot = {
  timestamp: new Date().toISOString(),
  market: { timestamp: new Date().toISOString(), source: 'loading', metrics: [], candles: [], notes: [] },
  sentiment: {
    market_sentiment_index: 0,
    global_sentiment_index: 0,
    sector_sentiment_index: 0,
    shock_score: 0,
    headlines: [],
  },
  prediction: {
    timestamp: new Date().toISOString(),
    direction: 'FLAT',
    expected_move_pct: 0,
    confidence: 0,
    risk_level: 'LOW',
    final_score: 0,
    reasons: [],
    what_changed: [],
    feature_snapshot: {
      market_score: 0,
      global_score: 0,
      news_score: 0,
      forex_score: 0,
      commodity_score: 0,
      final_score: 0,
      gap_pct: 0,
      volatility_score: 0,
      reason_terms: [],
    },
    sentiment_snapshot: {
      market_sentiment_index: 0,
      global_sentiment_index: 0,
      sector_sentiment_index: 0,
      shock_score: 0,
      headlines: [],
    },
  },
};

interface FnoAnalytics {
  symbol: string;
  underlying: string;
  call_oi: number | null;
  put_oi: number | null;
  pcr: number | null;
  status?: string;
  error?: string;
}

type DashboardTab = 'home' | 'portfolio' | 'news' | 'prediction';
const CORE_STREAM_SYMBOLS = [
  'NIFTY50', 'SENSEX', 'BANKNIFTY', 'NIFTYIT', 'NIFTYFINANCE',
  'CRUDEOIL', 'GOLD', 'USDINR', 'GIFTNIFTY',
];

function toUtcTimestamp(value: string | number | Date): number {
  if (typeof value === 'number') {
    return value > 1_000_000_000_000 ? Math.floor(value / 1000) : value;
  }

  const date = value instanceof Date ? value : new Date(value);
  return Math.floor(date.getTime() / 1000);
}

function normalizeChartPayload(payload: unknown): CandleDataPoint[] {
  const points = Array.isArray(payload)
    ? payload
    : Array.isArray((payload as { candles?: unknown[] })?.candles)
      ? ((payload as { candles: unknown[] }).candles ?? [])
      : Array.isArray((payload as { data?: unknown[] })?.data)
        ? ((payload as { data: unknown[] }).data ?? [])
        : [];

  const normalized: CandleDataPoint[] = [];

  for (const point of points) {
    const item = point as {
      time?: string | number;
      timestamp?: string | number;
      date?: string | number;
      open?: number;
      high?: number;
      low?: number;
      close?: number;
      volume?: number;
    };

    const rawTime = item.time ?? item.timestamp ?? item.date;
    if (rawTime == null) continue;

    const open = Number(item.open);
    const high = Number(item.high);
    const low = Number(item.low);
    const close = Number(item.close);

    if ([open, high, low, close].some((value) => Number.isNaN(value))) continue;

    normalized.push({
      time: toUtcTimestamp(rawTime) as CandleDataPoint['time'],
      open,
      high,
      low,
      close,
      volume: Number(item.volume ?? 0),
    });
  }

  return normalized.sort((a, b) => Number(a.time) - Number(b.time));
}

function formatNumber(value: number | null | undefined) {
  if (value == null || Number.isNaN(Number(value))) return '--';
  return Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

function getValueTone(value: number | null | undefined) {
  if (value == null || Number.isNaN(Number(value))) return 'text-white';
  return Number(value) >= 0 ? 'text-[#26a69a]' : 'text-[#ef5350]';
}

function formatPct(value: number | null | undefined) {
  if (value == null || Number.isNaN(Number(value))) return '0.00%';
  return `${Number(value) >= 0 ? '+' : ''}${Number(value).toFixed(2)}%`;
}

function getChangeTone(value: number | null | undefined) {
  if (value == null) return 'text-slate-400';
  return value >= 0 ? 'text-[#26a69a]' : 'text-[#ef5350]';
}

function getChangeBorder(item: MarketSummaryItem | undefined) {
  if (!item) {
    return 'border-[#1a1a1a] shadow-none';
  }
  const open = item.open ?? item.close;
  const current = item.close ?? open ?? 0;
  return current >= (open ?? current)
    ? 'border-[#26a69a]/60 shadow-[0_0_18px_rgba(38,166,154,0.16)]'
    : 'border-[#ef5350]/60 shadow-[0_0_18px_rgba(239,83,80,0.16)]';
}

function getRangePct(current: number | null | undefined, low: number | null | undefined, high: number | null | undefined) {
  if (current == null || low == null || high == null || high <= low) return 0;
  return Math.min(100, Math.max(0, ((current - low) / (high - low)) * 100));
}

function normalizeMarketSymbol(value: string) {
  return value.trim().toUpperCase().replace(/\s+/g, '').replace(/-/g, '_');
}

function placeholderSummary(symbol: string): MarketSummaryItem {
  const normalized = normalizeMarketSymbol(symbol);
  return {
    symbol: normalized,
    ticker: normalized,
    close: null,
    open: null,
    dayLow: null,
    dayHigh: null,
    percentageChange: null,
    status: 'loading',
    source: 'yfinance',
    timestamp: null,
  };
}

function packetToSummary(packet: Record<string, unknown>): MarketSummaryItem | null {
  const symbol = normalizeMarketSymbol(String(packet.symbol ?? packet.ticker ?? ''));
  if (!symbol) return null;

  const toNumber = (value: unknown) => {
    const number = Number(value);
    return Number.isFinite(number) ? number : null;
  };

  const close = toNumber(packet.close ?? packet.price ?? packet.lastPrice ?? packet.ltp);
  const change = toNumber(packet.percentageChange ?? packet.change ?? packet.pChange);
  const open = toNumber(packet.open);
  const dayLow = toNumber(packet.dayLow ?? packet.low);
  const dayHigh = toNumber(packet.dayHigh ?? packet.high);

  return {
    symbol,
    ticker: normalizeMarketSymbol(String(packet.ticker ?? symbol)),
    close,
    open,
    dayLow,
    dayHigh,
    percentageChange: change,
    status: String(packet.status ?? packet.mode ?? packet.source ?? 'live'),
    source: String(packet.source ?? 'yfinance'),
    timestamp: typeof packet.timestamp === 'string' ? packet.timestamp : new Date().toISOString(),
    error: typeof packet.error === 'string' ? packet.error : undefined,
  };
}

function streamPayloadSummaries(payload: Record<string, unknown>): MarketSummaryItem[] {
  if (payload.type === 'market_snapshot' && Array.isArray(payload.assets)) {
    return payload.assets
      .filter((asset): asset is Record<string, unknown> => Boolean(asset && typeof asset === 'object'))
      .map(packetToSummary)
      .filter((item): item is MarketSummaryItem => item !== null);
  }
  const summary = packetToSummary(payload);
  return summary ? [summary] : [];
}

function DashboardShell() {
  const [snapshot, setSnapshot] = useState<DashboardSnapshot>(initialState);
  const [activeTab, setActiveTab] = useState<DashboardTab>('home');
  const [selectedTicker, setSelectedTicker] = useState('NIFTY50');
  const [currentInterval, setCurrentInterval] = useState('1m');
  const [currentPeriod, setCurrentPeriod] = useState('3d');
  const [chartData, setChartData] = useState<CandleDataPoint[]>([]);
  const [chartLoading, setChartLoading] = useState(true);
  const [chartError, setChartError] = useState<string | null>(null);
  const [manualTickers, setManualTickers] = useState<string[]>([]);
  const [liveMarketMap, setLiveMarketMap] = useState<Record<string, MarketSummaryItem>>({});
  const [streamStatus, setStreamStatus] = useState<'connecting' | 'live' | 'error'>('connecting');
  const [streamUpdatedAt, setStreamUpdatedAt] = useState<string | null>(null);
  const [selectedNews, setSelectedNews] = useState<NewsItem | null>(null);
  const [fnoAnalytics, setFnoAnalytics] = useState<FnoAnalytics | null>(null);
  const [fnoLoading, setFnoLoading] = useState(false);
  const marketSocketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    const loadDashboard = async () => {
      try {
        const data = await fetchDashboard();
        if (!mounted || controller.signal.aborted) return;
        setSnapshot(data);
      } catch (error) {
        if (!mounted || controller.signal.aborted) return;
        console.error('Dashboard refresh failed', error);
      }
    };

    void loadDashboard();

    return () => {
      mounted = false;
      controller.abort();
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    const loadChart = async (showLoading: boolean) => {
      try {
        if (showLoading) setChartLoading(true);
        setChartError(null);

        const response = await authenticatedFetch(
          `${API_BASE_URL.replace(/\/$/, '')}/api/chart-data/${selectedTicker}?interval=${encodeURIComponent(currentInterval)}&period=${encodeURIComponent(currentPeriod)}`,
          {
            signal: controller.signal,
          },
        );

        if (!response.ok) {
          throw new Error(`Chart data request failed: ${response.status}`);
        }

        const payload = await response.json();
        if (!mounted || controller.signal.aborted) return;
        setChartData(normalizeChartPayload(payload));
      } catch (error) {
        if (!mounted || controller.signal.aborted) return;
        setChartError(error instanceof Error ? error.message : 'Failed to load chart data');
      } finally {
        if (mounted && showLoading) {
          setChartLoading(false);
        }
      }
    };

    void loadChart(true);

    return () => {
      mounted = false;
      controller.abort();
    };
  }, [selectedTicker, currentInterval, currentPeriod]);

  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    const loadInitialMarketSummary = async () => {
      try {
        const response = await authenticatedFetch(`${API_BASE_URL.replace(/\/$/, '')}/api/market-summary`, {
          signal: controller.signal,
        });
        if (!response.ok) {
          throw new Error(`Market summary request failed: ${response.status}`);
        }

        const payload = (await response.json()) as MarketSummaryItem[];
        if (!mounted || controller.signal.aborted || !Array.isArray(payload)) {
          return;
        }

        setLiveMarketMap((current) => {
          const next = { ...current };
          for (const item of payload) {
            if (!item?.symbol) continue;
            next[normalizeMarketSymbol(item.symbol)] = item;
          }
          return next;
        });
      } catch (error) {
        if (!mounted || controller.signal.aborted) return;
        console.error('Initial market summary load failed', error);
      }
    };

    void loadInitialMarketSummary();

    return () => {
      mounted = false;
      controller.abort();
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    const socket = new WebSocket(`${WS_BASE_URL}/ws/market-stream`);
    marketSocketRef.current = socket;

    const sendSubscription = () => {
      if (socket.readyState !== WebSocket.OPEN) return;
      const symbols = Array.from(new Set([...CORE_STREAM_SYMBOLS, ...manualTickers.map(normalizeMarketSymbol)]));
      socket.send(
        JSON.stringify({
          action: 'subscribe_many',
          symbols,
          mode: 'quote',
        }),
      );
    };

    socket.onopen = () => {
      if (!mounted) return;
      setStreamStatus('live');
      sendSubscription();
    };

    socket.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data as string) as Record<string, unknown>;
        if (String(payload.type ?? '').toLowerCase() === 'prediction_update' && payload.data && typeof payload.data === 'object') {
          setSnapshot((current) => ({
            ...current,
            prediction: payload.data as DashboardSnapshot['prediction'],
          }));
          return;
        }
        if (String(payload.type ?? '').toLowerCase() === 'fno_update' && payload.data && typeof payload.data === 'object') {
          const fno = payload.data as FnoAnalytics;
          setFnoAnalytics(fno);
          setFnoLoading(false);
          return;
        }
        if (String(payload.type ?? '').toLowerCase() === 'order_update') {
          return;
        }
        const summaries = streamPayloadSummaries(payload);
        if (!summaries.length) return;
        setLiveMarketMap((current) => {
          const next = { ...current };
          for (const summary of summaries) next[summary.symbol] = summary;
          return next;
        });
        setStreamUpdatedAt(new Date().toISOString());
      } catch (error) {
        console.error('Market stream decode failed', error);
      }
    };

    socket.onerror = () => {
      if (mounted) {
        setStreamStatus('error');
      }
    };

    socket.onclose = () => {
      if (mounted) {
        setStreamStatus('connecting');
      }
      if (marketSocketRef.current === socket) {
        marketSocketRef.current = null;
      }
    };

    return () => {
      mounted = false;
      socket.close();
      if (marketSocketRef.current === socket) {
        marketSocketRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    const socket = marketSocketRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      return;
    }

    const symbols = Array.from(new Set([...CORE_STREAM_SYMBOLS, ...manualTickers.map(normalizeMarketSymbol)]));
    socket.send(
      JSON.stringify({
        action: 'subscribe_many',
        symbols,
        mode: 'quote',
      }),
    );
  }, [manualTickers]);

  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    const loadFno = async () => {
      try {
        setFnoLoading(true);
        const response = await authenticatedFetch(`${API_BASE_URL.replace(/\/$/, '')}/api/fno-analytics/${encodeURIComponent(selectedTicker)}`, {
          signal: controller.signal,
        });
        if (!response.ok) {
          throw new Error(`F&O analytics request failed: ${response.status}`);
        }
        const payload = (await response.json()) as FnoAnalytics;
        if (!mounted || controller.signal.aborted) return;
        setFnoAnalytics(payload);
      } catch (error) {
        if (!mounted || controller.signal.aborted) return;
        setFnoAnalytics({
          symbol: selectedTicker,
          underlying: selectedTicker,
          call_oi: null,
          put_oi: null,
          pcr: null,
          status: 'fallback_unavailable',
          error: error instanceof Error ? error.message : 'F&O analytics unavailable',
        });
      } finally {
        if (mounted) setFnoLoading(false);
      }
    };

    void loadFno();

    return () => {
      mounted = false;
      controller.abort();
    };
  }, [selectedTicker]);

  const watchlistItems = useMemo(() => {
    const symbols = Array.from(new Set([...CORE_STREAM_SYMBOLS, ...manualTickers.map(normalizeMarketSymbol)]));
    return symbols.map((symbol) => liveMarketMap[symbol] ?? placeholderSummary(symbol));
  }, [liveMarketMap, manualTickers]);

  const selectedSummary = useMemo(
    () => liveMarketMap[normalizeMarketSymbol(selectedTicker)] ?? placeholderSummary(selectedTicker),
    [liveMarketMap, selectedTicker],
  );

  const selectedOpen = selectedSummary?.open ?? selectedSummary?.close ?? null;
  const selectedClose = selectedSummary?.close ?? null;
  const selectedLow = selectedSummary?.dayLow ?? null;
  const selectedHigh = selectedSummary?.dayHigh ?? null;
  const selectedPct = selectedSummary?.percentageChange ?? null;
  const rangeFill = getRangePct(selectedClose, selectedLow, selectedHigh);

  const liveTime = new Date().toLocaleTimeString('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
    timeZone: 'Asia/Kolkata',
  });

  const chartHeadlines = snapshot.sentiment.headlines;

  return (
    <main className="relative h-screen overflow-hidden bg-[#121212] text-white">
      {activeTab !== 'home' ? (
        <button
          type="button"
          onClick={() => setActiveTab('home')}
          className="absolute left-4 top-4 z-50 inline-flex items-center gap-2 rounded-sm border border-[#1a1a1a] bg-[#050505] px-3 py-2 text-sm text-white transition hover:border-[#262626] hover:bg-[#0a0a0a]"
        >
          <ArrowLeft size={16} />
          &lt;-- Back to Home
        </button>
      ) : null}

      <div className="relative z-10 grid h-full grid-cols-[300px_minmax(0,1fr)_360px] grid-rows-[minmax(0,1fr)_56px]">
        <WatchlistPanel
          items={watchlistItems}
          selectedTicker={selectedTicker}
          onSelectTicker={setSelectedTicker}
          onAddTicker={(ticker) => {
            setManualTickers((current) => (current.includes(ticker) ? current : [...current, ticker]));
          }}
        />

        <section className="min-w-0 overflow-hidden bg-[#121212] p-4">
          <div className="mx-auto flex h-full max-w-[1420px] min-h-0 flex-col gap-4">
            <header className="flex flex-wrap items-center justify-between gap-3 rounded-sm border border-[#1a1a1a] bg-[#1a1b1e] px-4 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)] backdrop-blur-[10px]">
              <div>
                <p className="text-[11px] uppercase tracking-[0.35em] text-white">AI Trading Terminal</p>
                <h1 className="mt-1 text-xl font-semibold text-white">MarketDrishti</h1>
              </div>

              <div className="flex flex-wrap items-center gap-2 rounded-sm border border-[#1a1a1a] bg-[#121212] p-1 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                {[
                  { key: 'home' as const, label: 'Home' },
                  { key: 'portfolio' as const, label: 'Portfolio' },
                  { key: 'news' as const, label: 'News' },
                  { key: 'prediction' as const, label: 'Prediction' },
                ].map((tab) => (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setActiveTab(tab.key)}
                    className={`rounded-sm px-4 py-2 text-xs uppercase tracking-[0.25em] transition ${
                      activeTab === tab.key
                        ? 'bg-[#020202] text-white shadow-[0_0_14px_rgba(255,255,255,0.06)]'
                        : 'text-white/60 hover:bg-[#020202] hover:text-white'
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-3 text-sm">
                <span className="inline-flex items-center gap-2 rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-2 font-mono text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                  <Clock3 size={16} className="text-white/60" />
                  {liveTime} IST
                </span>
                <span className="inline-flex items-center gap-2 rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-2 font-mono text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                  <span className={`h-2.5 w-2.5 rounded-full ${streamStatus === 'live' ? 'bg-[#26a69a]' : streamStatus === 'error' ? 'bg-[#ef5350]' : 'bg-slate-500'}`} />
                  {streamStatus === 'live' ? 'Live WS' : streamStatus === 'error' ? 'Socket Error' : 'Connecting'}
                </span>
                <span className="inline-flex items-center gap-2 rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-2 font-mono text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                  {chartError ? chartError : 'Yahoo market stream'}
                </span>
                <span className="inline-flex items-center gap-2 rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-2 font-mono text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                  {streamUpdatedAt ? new Date(streamUpdatedAt).toLocaleTimeString('en-IN', { hour12: true, timeZone: 'Asia/Kolkata' }) : 'Waiting'}
                </span>
              </div>
            </header>

            <div className="min-h-0 flex-1 overflow-y-auto pr-1">
              {activeTab === 'home' ? (
                <div className="grid gap-4">
                  <section className="rounded-sm border border-[#1a1a1a] bg-[#1a1b1e] p-2 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                    <TradingChart
                      ticker={selectedTicker}
                      data={chartData}
                      loading={chartLoading}
                      activeInterval={currentInterval}
                      activePeriod={currentPeriod}
                      wsUrl={`${WS_BASE_URL}/ws/market-stream`}
                      onTimeframeChange={(interval, period) => {
                        setCurrentInterval(interval);
                        setCurrentPeriod(period);
                      }}
                    />
                  </section>

                  <div className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
                    <section className="rounded-sm border border-[#1a1a1a] bg-[#1a1b1e] p-4 backdrop-blur-[10px] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)] transition hover:scale-[1.01] hover:border-[#262626]">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-[11px] uppercase tracking-[0.35em] text-white">Today&apos;s Range</p>
                          <h3 className="mt-1 text-base font-semibold text-white">{selectedTicker} overview</h3>
                        </div>
                        <div className={`font-mono text-sm ${getValueTone(selectedPct)}`}>{formatPct(selectedPct)}</div>
                      </div>

                      <div className="mt-4 grid gap-3 md:grid-cols-3">
                        <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                          <p className="text-[11px] uppercase tracking-[0.25em] text-white">Open</p>
                          <p className={`mt-2 font-mono ${getValueTone(selectedOpen)}`}>{formatNumber(selectedOpen)}</p>
                        </div>
                        <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                          <p className="text-[11px] uppercase tracking-[0.25em] text-white">Day Low</p>
                          <p className="mt-2 font-mono text-[#ef5350]">{formatNumber(selectedLow)}</p>
                        </div>
                        <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                          <p className="text-[11px] uppercase tracking-[0.25em] text-white">Day High</p>
                          <p className="mt-2 font-mono text-[#26a69a]">{formatNumber(selectedHigh)}</p>
                        </div>
                      </div>

                      <div className="mt-4">
                        <div className="mb-2 flex items-center justify-between text-[11px] uppercase tracking-[0.25em] text-white">
                          <span>Low / High Progress</span>
                          <span>{rangeFill.toFixed(0)}%</span>
                        </div>
                        <div className="h-3 overflow-hidden rounded-full bg-[#111111]">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-[#ef5350] via-[#ffffff] to-[#26a69a]"
                            style={{ width: `${Math.max(4, rangeFill)}%` }}
                          />
                        </div>
                      </div>

                      <div className="mt-4 rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                        <p className="text-[11px] uppercase tracking-[0.25em] text-white">Live Note</p>
                        <p className="mt-2 font-mono text-sm text-white/80">
                          {selectedSummary?.status === 'live_fallback'
                            ? 'Sidebar is currently using the live stream cache.'
                            : 'Live quote stream is currently active.'}
                        </p>
                      </div>
                    </section>

                    <section className="rounded-sm border border-[#1a1a1a] bg-[#1a1b1e] p-4 backdrop-blur-[10px] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)] transition hover:scale-[1.01] hover:border-[#262626]">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-[11px] uppercase tracking-[0.35em] text-white">F&O Analytics</p>
                          <h3 className="mt-1 text-base font-semibold text-white">PCR & Open Interest</h3>
                        </div>
                        <span className="font-mono text-xs uppercase tracking-[0.25em] text-white/70">
                          {fnoLoading ? 'Refreshing' : fnoAnalytics?.status ?? 'Live'}
                        </span>
                      </div>

                      <div className="mt-4 grid gap-3">
                        <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                          <p className="text-[11px] uppercase tracking-[0.25em] text-white">PCR</p>
                          <p className="mt-2 font-mono text-xl text-white">
                            {fnoAnalytics?.pcr == null ? '--' : fnoAnalytics.pcr.toFixed(2)}
                          </p>
                        </div>
                        <div className="grid grid-cols-2 gap-3">
                          <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                            <p className="text-[11px] uppercase tracking-[0.25em] text-white">Call OI</p>
                            <p className="mt-2 font-mono text-white">
                              {fnoAnalytics?.call_oi == null ? '--' : formatNumber(fnoAnalytics.call_oi)}
                            </p>
                          </div>
                          <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                            <p className="text-[11px] uppercase tracking-[0.25em] text-white">Put OI</p>
                            <p className="mt-2 font-mono text-white">
                              {fnoAnalytics?.put_oi == null ? '--' : formatNumber(fnoAnalytics.put_oi)}
                            </p>
                          </div>
                        </div>
                        <div className="rounded-sm border border-[#1a1a1a] bg-[#121212] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                          <p className="text-[11px] uppercase tracking-[0.25em] text-white">Underlying</p>
                          <p className="mt-2 font-mono text-white">{fnoAnalytics?.underlying ?? selectedTicker}</p>
                          {fnoAnalytics?.error ? (
                            <p className="mt-2 text-[11px] uppercase tracking-[0.18em] text-[#ef5350]">
                              {fnoAnalytics.error}
                            </p>
                          ) : null}
                        </div>
                      </div>
                    </section>
                  </div>

                  <TerminalStats
                    marketScore={snapshot.prediction.feature_snapshot.market_score}
                    newsScore={snapshot.prediction.feature_snapshot.news_score}
                    forexScore={snapshot.prediction.feature_snapshot.forex_score}
                    risk={snapshot.prediction.risk_level}
                    confidence={snapshot.prediction.confidence}
                    direction={snapshot.prediction.direction}
                  />
                </div>
              ) : activeTab === 'portfolio' ? (
                <PortfolioPage />
              ) : activeTab === 'prediction' ? (
                <PredictionView />
              ) : (
                <LiveNewsPage />
              )}
            </div>
          </div>
        </section>

        <aside className="min-w-0 overflow-y-auto border-l border-[#1a1a1a] bg-[#1a1b1e] p-4 backdrop-blur-[10px]">
          <div className="space-y-4">
            <OrderExecutionPanel />
            <SentimentPanel sentiment={snapshot.sentiment} />

            <section className="rounded-sm border border-[#1a1a1a] bg-[#121212] p-4 backdrop-blur-[10px] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)] transition hover:border-[#262626]">
              <div className="border-b border-[#1a1a1a] pb-3">
                <p className="text-[11px] uppercase tracking-[0.35em] text-white">News & Insights</p>
                <h3 className="mt-1 text-base font-semibold text-white">Click any headline</h3>
              </div>
              <div className="mt-4">
                <NewsPanel headlines={chartHeadlines} onSelectHeadline={(item) => setSelectedNews(item)} />
              </div>
            </section>
          </div>
        </aside>

        <TerminalTicker headlines={chartHeadlines} />
      </div>

      {selectedNews ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 px-4">
          <div className="w-full max-w-3xl rounded-sm border border-[#1a1a1a] bg-[#050505] p-5 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-[11px] uppercase tracking-[0.35em] text-white">{selectedNews.source}</p>
                <h3 className="mt-2 text-xl font-semibold text-white">{selectedNews.title}</h3>
                <p className="mt-2 text-sm text-white/70">{selectedNews.category}</p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedNews(null)}
                className="rounded-sm border border-[#1a1a1a] bg-[#020202] p-2 text-white/70 transition hover:border-[#262626] hover:text-white"
              >
                <X size={18} />
              </button>
            </div>

            <div className="mt-4 rounded-sm border border-[#1a1a1a] bg-[#121212] p-4">
              <p className="text-[11px] uppercase tracking-[0.25em] text-white">Summary</p>
              <p className="mt-2 text-sm leading-7 text-white/80">
                {selectedNews.summary ?? 'No summary available for this item.'}
              </p>
            </div>

            <div className="mt-4 flex items-center justify-between gap-3">
              <p className={`font-mono text-sm ${selectedNews.sentiment >= 0 ? 'text-[#26a69a]' : 'text-[#ef5350]'}`}>
                Impact {selectedNews.impact.toFixed(4)} | Sentiment {selectedNews.sentiment.toFixed(4)}
              </p>
              {selectedNews.url ? (
                <a
                  href={selectedNews.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-sm border border-[#1a1a1a] bg-[#020202] px-3 py-2 text-sm text-white transition hover:border-[#262626] hover:bg-[#0a0a0a]"
                >
                  Open article
                  <ExternalLink size={16} />
                </a>
              ) : null}
            </div>
          </div>
        </div>
      ) : null}

      <div className="pointer-events-none absolute left-0 top-0 z-0 h-full w-full bg-[radial-gradient(circle_at_top_left,rgba(0,210,255,0.12),transparent_30%),radial-gradient(circle_at_top_right,rgba(0,255,136,0.08),transparent_26%),radial-gradient(circle_at_bottom_right,rgba(255,51,102,0.08),transparent_24%)]" />
      <div className="pointer-events-none absolute inset-0 z-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:64px_64px] opacity-20" />
    </main>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/*" element={<DashboardShell />} />
      </Routes>
    </BrowserRouter>
  );
}
