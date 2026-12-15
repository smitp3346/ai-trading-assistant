import { useEffect, useMemo, useRef, useState, type MutableRefObject } from 'react';
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  LineSeries,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type UTCTimestamp,
} from 'lightweight-charts';

export type CandleDataPoint = {
  time: UTCTimestamp;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
};

type TimeframeOption = {
  label: string;
  interval: string;
  period: string;
};

type IndicatorState = {
  volume: boolean;
  rsi: boolean;
  macd: boolean;
};

type OhlcHover = {
  open: number;
  high: number;
  low: number;
  close: number;
} | null;

type IndicatorPoint = {
  time: UTCTimestamp;
  value: number;
};

type HistogramPoint = {
  time: UTCTimestamp;
  value: number;
  color: string;
};

interface TradingChartProps {
  ticker: string;
  data: CandleDataPoint[];
  loading?: boolean;
  activeInterval: string;
  activePeriod: string;
  onTimeframeChange: (interval: string, period: string) => void;
  wsUrl?: string;
}

const TIMEFRAMES: TimeframeOption[] = [
  { label: '1m', interval: '1m', period: '3d' },
  { label: '3m', interval: '2m', period: '3d' },
  { label: '5m', interval: '5m', period: '5d' },
  { label: '1h', interval: '1h', period: '1mo' },
  { label: '1D', interval: '1d', period: '1y' },
  { label: '1W', interval: '1wk', period: '2y' },
];

function normalizeCandles(data: CandleDataPoint[]) {
  return data
    .map((point) => ({
      time: point.time,
      open: point.open,
      high: point.high,
      low: point.low,
      close: point.close,
      volume: Number(point.volume ?? 0),
    }))
    .sort((a, b) => Number(a.time) - Number(b.time));
}

function destroyChart(chartRef: MutableRefObject<IChartApi | null>, seriesRef: MutableRefObject<ISeriesApi<'Candlestick'> | null>) {
  if (seriesRef.current) {
    try {
      seriesRef.current.setData([]);
    } catch {
      // ignore teardown errors
    }
    seriesRef.current = null;
  }

  if (chartRef.current) {
    chartRef.current.remove();
    chartRef.current = null;
  }
}

function calculateEma(values: number[], period: number) {
  if (values.length === 0) return [];
  const multiplier = 2 / (period + 1);
  const ema: number[] = [];
  let previous = values[0];
  ema.push(previous);
  for (let index = 1; index < values.length; index += 1) {
    previous = values[index] * multiplier + previous * (1 - multiplier);
    ema.push(previous);
  }
  return ema;
}

function calculateRsi(candles: CandleDataPoint[], period = 14): IndicatorPoint[] {
  if (candles.length <= period) return [];
  const closes = candles.map((point) => point.close);
  const points: IndicatorPoint[] = [];

  let gains = 0;
  let losses = 0;
  for (let index = 1; index <= period; index += 1) {
    const delta = closes[index] - closes[index - 1];
    if (delta >= 0) gains += delta;
    else losses += Math.abs(delta);
  }

  let avgGain = gains / period;
  let avgLoss = losses / period;
  const firstRsi = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  points.push({ time: candles[period].time, value: Number(firstRsi.toFixed(2)) });

  for (let index = period + 1; index < closes.length; index += 1) {
    const delta = closes[index] - closes[index - 1];
    const gain = Math.max(delta, 0);
    const loss = Math.max(-delta, 0);
    avgGain = (avgGain * (period - 1) + gain) / period;
    avgLoss = (avgLoss * (period - 1) + loss) / period;
    const rsi = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
    points.push({ time: candles[index].time, value: Number(rsi.toFixed(2)) });
  }

  return points;
}

function calculateMacd(candles: CandleDataPoint[]) {
  const closes = candles.map((point) => point.close);
  const ema12 = calculateEma(closes, 12);
  const ema26 = calculateEma(closes, 26);
  const macdLine: IndicatorPoint[] = [];

  for (let index = 0; index < closes.length; index += 1) {
    const fast = ema12[index];
    const slow = ema26[index];
    if (fast == null || slow == null) continue;
    macdLine.push({ time: candles[index].time, value: Number((fast - slow).toFixed(4)) });
  }

  const signalValues = calculateEma(macdLine.map((point) => point.value), 9);
  const signalLine: IndicatorPoint[] = signalValues.map((value, index) => ({
    time: macdLine[index].time,
    value: Number(value.toFixed(4)),
  }));

  const histogram: HistogramPoint[] = [];
  macdLine.forEach((point, index) => {
    const signalValue = signalLine[index]?.value;
    if (signalValue == null) return;
    const delta = point.value - signalValue;
    histogram.push({
      time: point.time,
      value: Number(delta.toFixed(4)),
      color: delta >= 0 ? 'rgba(38,166,154,0.65)' : 'rgba(239,83,80,0.65)',
    });
  });

  return { macdLine, signalLine, histogram };
}

function formatOhlc(ohlc: OhlcHover | null) {
  if (!ohlc) {
    return null;
  }
  const tone = ohlc.close >= ohlc.open ? 'text-[#26a69a]' : 'text-[#ef5350]';
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="text-white">O:</span>
      <span className={tone}>{ohlc.open.toFixed(2)}</span>
      <span className="text-white">| H:</span>
      <span className={tone}>{ohlc.high.toFixed(2)}</span>
      <span className="text-white">| L:</span>
      <span className={tone}>{ohlc.low.toFixed(2)}</span>
      <span className="text-white">| C:</span>
      <span className={tone}>{ohlc.close.toFixed(2)}</span>
    </div>
  );
}

const WRAP_FRAME = 'border border-[#1a1a1a] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]';
const SUBPANEL_FRAME = 'border border-[#1a1a1a] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]';

function intervalToSeconds(interval: string) {
  const normalized = interval.trim().toLowerCase();
  if (normalized === '1m') return 60;
  if (normalized === '2m' || normalized === '3m') return 120;
  if (normalized === '5m') return 300;
  if (normalized === '15m') return 900;
  if (normalized === '30m') return 1800;
  if (normalized === '1h' || normalized === '60m') return 3600;
  if (normalized === '1d' || normalized === '1day') return 86400;
  if (normalized === '1wk' || normalized === '1w') return 604800;
  return 60;
}

function safeNumber(value: unknown) {
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function extractStreamPacket(payload: unknown) {
  const root = (payload as { Data?: unknown; data?: unknown })?.Data ?? (payload as { data?: unknown })?.data ?? payload;
  const source = root as Record<string, unknown> | null;

  if (!source || typeof source !== 'object') {
    return null;
  }

  const symbol =
    String(
      source.symbol ??
        source.Symbol ??
        source.ticker ??
        source.Ticker ??
        source.tradingSymbol ??
        source.securitySymbol ??
        source.securityId ??
        source.securityID ??
        '',
    ).trim().toUpperCase() || null;

  const timestampValue =
    source.timestamp ??
    source.Timestamp ??
    source.time ??
    source.Time ??
    source.lastTradeTime ??
    source.exchange_time ??
    source.trade_time;

  const rawTime =
    typeof timestampValue === 'number'
      ? timestampValue > 1_000_000_000_000
        ? Math.floor(timestampValue / 1000)
        : Math.floor(timestampValue)
      : timestampValue instanceof Date
        ? Math.floor(timestampValue.getTime() / 1000)
        : typeof timestampValue === 'string'
          ? Math.floor(new Date(timestampValue).getTime() / 1000)
          : Math.floor(Date.now() / 1000);

  const close = safeNumber(
    source.close ??
      source.Close ??
      source.lastPrice ??
      source.ltp ??
      source.price ??
      source.currentPrice ??
      source.last_traded_price ??
      source.lastTradePrice,
  );
  const open = safeNumber(source.open ?? source.Open ?? source.openPrice ?? source.dayOpen);
  const high = safeNumber(source.high ?? source.High ?? source.dayHigh ?? source.highPrice);
  const low = safeNumber(source.low ?? source.Low ?? source.dayLow ?? source.lowPrice);
  const volume = safeNumber(source.volume ?? source.Volume ?? source.totalVolume ?? source.tradedQty ?? source.quantity);

  if (symbol == null || close == null) {
    return null;
  }

  return {
    symbol,
    time: rawTime,
    open,
    high,
    low,
    close,
    volume,
  };
}

export function TradingChart({
  ticker,
  data,
  loading = false,
  activeInterval,
  activePeriod,
  onTimeframeChange,
  wsUrl,
}: TradingChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const volumeContainerRef = useRef<HTMLDivElement | null>(null);
  const rsiContainerRef = useRef<HTMLDivElement | null>(null);
  const macdContainerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const volumeChartRef = useRef<IChartApi | null>(null);
  const volumeSeriesRef = useRef<ISeriesApi<'Histogram'> | null>(null);
  const rsiChartRef = useRef<IChartApi | null>(null);
  const rsiSeriesRef = useRef<ISeriesApi<'Line'> | null>(null);
  const macdChartRef = useRef<IChartApi | null>(null);
  const macdLineRef = useRef<ISeriesApi<'Line'> | null>(null);
  const macdSignalRef = useRef<ISeriesApi<'Line'> | null>(null);
  const macdHistogramRef = useRef<ISeriesApi<'Histogram'> | null>(null);
  const socketRef = useRef<WebSocket | null>(null);
  const normalizedDataRef = useRef<CandleDataPoint[]>([]);
  const liveCandleRef = useRef<CandleDataPoint | null>(null);
  const lastBucketRef = useRef<number | null>(null);
  const [indicators, setIndicators] = useState<IndicatorState>({ volume: true, rsi: false, macd: false });
  const [hoverOhlc, setHoverOhlc] = useState<OhlcHover>(null);

  const normalizedData = useMemo(() => normalizeCandles(data), [data]);
  const volumeData = useMemo<HistogramPoint[]>(
    () =>
      normalizedData.map((point) => ({
        time: point.time,
        value: Number(point.volume ?? 0),
        color: point.close >= point.open ? 'rgba(38,166,154,0.55)' : 'rgba(239,83,80,0.55)',
      })),
    [normalizedData],
  );
  const rsiData = useMemo(() => calculateRsi(normalizedData), [normalizedData]);
  const macdData = useMemo(() => calculateMacd(normalizedData), [normalizedData]);

  useEffect(() => {
    normalizedDataRef.current = normalizedData;
  }, [normalizedData]);

  useEffect(() => {
    if (!containerRef.current) return;

    destroyChart(chartRef, seriesRef);

    const container = containerRef.current;
    const chart = createChart(container, {
      autoSize: false,
      width: container.clientWidth,
      height: container.clientHeight,
      layout: {
        background: { type: ColorType.Solid, color: '#020202' },
        textColor: '#ffffff',
        fontFamily: 'JetBrains Mono, Roboto Mono, monospace',
      },
      grid: {
        vertLines: { color: 'rgba(255, 255, 255, 0.05)' },
        horzLines: { color: 'rgba(255, 255, 255, 0.05)' },
      },
      rightPriceScale: {
        borderColor: 'rgba(255, 255, 255, 0.08)',
      },
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
        borderColor: 'rgba(255, 255, 255, 0.08)',
      },
      crosshair: {
        vertLine: { color: 'rgba(255, 255, 255, 0.25)' },
        horzLine: { color: 'rgba(255, 255, 255, 0.18)' },
      },
    });

    const series = chart.addSeries(CandlestickSeries, {
      upColor: '#26a69a',
      downColor: '#ef5350',
      borderVisible: false,
      wickUpColor: '#26a69a',
      wickDownColor: '#ef5350',
    });

    chartRef.current = chart;
    seriesRef.current = series;

    const handleCrosshairMove = (param: Parameters<typeof chart.subscribeCrosshairMove>[0] extends (arg: infer A) => void ? A : never) => {
      const timeValue = param?.time;
      if (typeof timeValue !== 'number') {
        const latestSeries = normalizedDataRef.current;
        setHoverOhlc(latestSeries.length ? latestSeries[latestSeries.length - 1] : null);
        return;
      }
      const currentSeries = normalizedDataRef.current;
      const candle = currentSeries.find((point) => Number(point.time) === Number(timeValue));
      setHoverOhlc(
        candle
          ? {
              open: candle.open,
              high: candle.high,
              low: candle.low,
              close: candle.close,
            }
            : currentSeries.length
              ? {
                  open: currentSeries[currentSeries.length - 1].open,
                  high: currentSeries[currentSeries.length - 1].high,
                  low: currentSeries[currentSeries.length - 1].low,
                  close: currentSeries[currentSeries.length - 1].close,
                }
              : null,
      );
    };

    chart.subscribeCrosshairMove(handleCrosshairMove);

    const resizeObserver = new ResizeObserver(() => {
      chart.applyOptions({ width: container.clientWidth, height: container.clientHeight });
    });
    resizeObserver.observe(container);
    chart.applyOptions({ width: container.clientWidth, height: container.clientHeight });

    return () => {
      chart.unsubscribeCrosshairMove(handleCrosshairMove);
      resizeObserver.disconnect();
      destroyChart(chartRef, seriesRef);
    };
  }, [ticker]);

  useEffect(() => {
    if (!seriesRef.current || !chartRef.current) return;
    seriesRef.current.setData(normalizedData);
    if (normalizedData.length > 0) {
      chartRef.current.timeScale().fitContent();
      const latest = normalizedData[normalizedData.length - 1];
      liveCandleRef.current = latest;
      lastBucketRef.current = Math.floor(Number(latest.time) / intervalToSeconds(activeInterval)) * intervalToSeconds(activeInterval);
      setHoverOhlc({
        open: latest.open,
        high: latest.high,
        low: latest.low,
        close: latest.close,
      });
    }
  }, [normalizedData]);

  useEffect(() => {
    if (!wsUrl || !chartRef.current || !seriesRef.current) {
      return;
    }

    if (socketRef.current) {
      socketRef.current.close();
      socketRef.current = null;
    }

    const socket = new WebSocket(wsUrl);
    socketRef.current = socket;

    socket.onopen = () => {
      socket.send(
        JSON.stringify({
          action: 'subscribe',
          symbol: ticker,
          mode: 'quote',
          interval: activeInterval,
        }),
      );
    };

    socket.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data as string);
        const packet = extractStreamPacket(payload);
        if (!packet || packet.symbol !== ticker.trim().toUpperCase()) {
          return;
        }

        const bucketSeconds = intervalToSeconds(activeInterval);
        const bucketTime = Math.floor(packet.time / bucketSeconds) * bucketSeconds;
        const previous = liveCandleRef.current;
        const isSameBucket = previous != null && lastBucketRef.current === bucketTime;

        const nextCandle: CandleDataPoint = previous
          ? {
              time: bucketTime as CandleDataPoint['time'],
              open: isSameBucket ? previous.open : previous.close,
              high: isSameBucket ? Math.max(previous.high, packet.high ?? packet.close) : Math.max(previous.close, packet.high ?? packet.close),
              low: isSameBucket ? Math.min(previous.low, packet.low ?? packet.close) : Math.min(previous.close, packet.low ?? packet.close),
              close: packet.close,
              volume: isSameBucket ? (previous.volume ?? 0) + (packet.volume ?? 0) : packet.volume ?? 0,
            }
          : {
              time: bucketTime as CandleDataPoint['time'],
              open: packet.open ?? packet.close,
              high: packet.high ?? packet.close,
              low: packet.low ?? packet.close,
              close: packet.close,
              volume: packet.volume ?? 0,
            };

        liveCandleRef.current = nextCandle;
        lastBucketRef.current = bucketTime;
        seriesRef.current?.update(nextCandle);
        chartRef.current?.timeScale().scrollToRealTime();
      } catch {
        // ignore malformed packets
      }
    };

    socket.onerror = () => {
      // keep the chart running if the socket briefly drops
    };

    socket.onclose = () => {
      if (socketRef.current === socket) {
        socketRef.current = null;
      }
    };

    return () => {
      socket.close();
      if (socketRef.current === socket) {
        socketRef.current = null;
      }
    };
  }, [wsUrl, ticker, activeInterval]);

  useEffect(() => {
    if (!indicators.volume) {
      if (volumeChartRef.current) {
        volumeChartRef.current.remove();
        volumeChartRef.current = null;
        volumeSeriesRef.current = null;
      }
      return;
    }

    if (!volumeContainerRef.current) return;
    if (volumeChartRef.current && volumeSeriesRef.current) {
      volumeSeriesRef.current.setData(volumeData);
      volumeChartRef.current.timeScale().fitContent();
      return;
    }

    const container = volumeContainerRef.current;
    const chart = createChart(container, {
      autoSize: false,
      width: container.clientWidth,
      height: 110,
      layout: {
        background: { type: ColorType.Solid, color: '#000000' },
        textColor: '#94a3b8',
        fontFamily: 'JetBrains Mono, Roboto Mono, monospace',
      },
      grid: {
        vertLines: { color: 'rgba(18, 18, 18, 0.9)' },
        horzLines: { color: 'rgba(18, 18, 18, 0.9)' },
      },
      rightPriceScale: { borderColor: 'rgba(18, 18, 18, 0.95)' },
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
        borderColor: 'rgba(18, 18, 18, 0.95)',
      },
    });
    const series = chart.addSeries(HistogramSeries, {
      priceFormat: { type: 'volume' },
      color: 'rgba(38,166,154,0.55)',
      priceLineVisible: false,
      lastValueVisible: false,
    });
    chart.applyOptions({ width: container.clientWidth, height: 110 });
    volumeChartRef.current = chart;
    volumeSeriesRef.current = series;
    series.setData(volumeData);
    chart.timeScale().fitContent();

    const resizeObserver = new ResizeObserver(() => {
      chart.applyOptions({ width: container.clientWidth, height: 110 });
    });
    resizeObserver.observe(container);

    return () => {
      resizeObserver.disconnect();
    };
  }, [indicators.volume, volumeData]);

  useEffect(() => {
    if (!indicators.rsi) {
      if (rsiChartRef.current) {
        rsiChartRef.current.remove();
        rsiChartRef.current = null;
        rsiSeriesRef.current = null;
      }
      return;
    }

    if (!rsiContainerRef.current) return;
    if (rsiChartRef.current && rsiSeriesRef.current) {
      rsiSeriesRef.current.setData(rsiData);
      rsiChartRef.current.timeScale().fitContent();
      return;
    }

    const container = rsiContainerRef.current;
    const chart = createChart(container, {
      autoSize: false,
      width: container.clientWidth,
      height: 110,
      layout: {
        background: { type: ColorType.Solid, color: '#000000' },
        textColor: '#94a3b8',
        fontFamily: 'JetBrains Mono, Roboto Mono, monospace',
      },
      grid: {
        vertLines: { color: 'rgba(18, 18, 18, 0.9)' },
        horzLines: { color: 'rgba(18, 18, 18, 0.9)' },
      },
      rightPriceScale: { borderColor: 'rgba(18, 18, 18, 0.95)' },
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
        borderColor: 'rgba(18, 18, 18, 0.95)',
      },
    });
    const series = chart.addSeries(LineSeries, {
      color: '#ffffff',
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: false,
    });
    chart.applyOptions({ width: container.clientWidth, height: 110 });
    rsiChartRef.current = chart;
    rsiSeriesRef.current = series;
    series.setData(rsiData);
    chart.timeScale().fitContent();

    const resizeObserver = new ResizeObserver(() => {
      chart.applyOptions({ width: container.clientWidth, height: 110 });
    });
    resizeObserver.observe(container);

    return () => {
      resizeObserver.disconnect();
    };
  }, [indicators.rsi, rsiData]);

  useEffect(() => {
    if (!indicators.macd) {
      if (macdChartRef.current) {
        macdChartRef.current.remove();
        macdChartRef.current = null;
        macdLineRef.current = null;
        macdSignalRef.current = null;
        macdHistogramRef.current = null;
      }
      return;
    }

    if (!macdContainerRef.current) return;
    if (macdChartRef.current && macdLineRef.current && macdSignalRef.current && macdHistogramRef.current) {
      macdLineRef.current.setData(macdData.macdLine);
      macdSignalRef.current.setData(macdData.signalLine);
      macdHistogramRef.current.setData(macdData.histogram);
      macdChartRef.current.timeScale().fitContent();
      return;
    }

    const container = macdContainerRef.current;
    const chart = createChart(container, {
      autoSize: false,
      width: container.clientWidth,
      height: 130,
      layout: {
        background: { type: ColorType.Solid, color: '#000000' },
        textColor: '#94a3b8',
        fontFamily: 'JetBrains Mono, Roboto Mono, monospace',
      },
      grid: {
        vertLines: { color: 'rgba(18, 18, 18, 0.9)' },
        horzLines: { color: 'rgba(18, 18, 18, 0.9)' },
      },
      rightPriceScale: { borderColor: 'rgba(18, 18, 18, 0.95)' },
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
        borderColor: 'rgba(18, 18, 18, 0.95)',
      },
    });
    const macdLine = chart.addSeries(LineSeries, {
      color: '#ffffff',
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: false,
    });
    const signalLine = chart.addSeries(LineSeries, {
      color: '#ff3366',
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: false,
    });
    const histogram = chart.addSeries(HistogramSeries, {
      priceFormat: { type: 'volume' },
      priceLineVisible: false,
      lastValueVisible: false,
    });
    chart.applyOptions({ width: container.clientWidth, height: 130 });
    macdChartRef.current = chart;
    macdLineRef.current = macdLine;
    macdSignalRef.current = signalLine;
    macdHistogramRef.current = histogram;
    macdLine.setData(macdData.macdLine);
    signalLine.setData(macdData.signalLine);
    histogram.setData(macdData.histogram);
    chart.timeScale().fitContent();

    const resizeObserver = new ResizeObserver(() => {
      chart.applyOptions({ width: container.clientWidth, height: 130 });
    });
    resizeObserver.observe(container);

    return () => {
      resizeObserver.disconnect();
    };
  }, [indicators.macd, macdData]);

  const activeKey = `${activeInterval}:${activePeriod}`;

  return (
    <section className={`flex min-h-[520px] flex-col overflow-hidden rounded-sm bg-[#050505] ${WRAP_FRAME}`}>
      <div className="border-b border-[#1a1a1a] px-5 py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[11px] uppercase tracking-[0.35em] text-white">Market Terminal</p>
            <h2 className="mt-1 text-xl font-semibold text-white">{ticker} Chart</h2>
          </div>
          <span className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-3 py-1 font-mono text-xs uppercase tracking-[0.25em] text-white">
            <span className={`mr-2 inline-block h-2 w-2 rounded-full ${loading ? 'bg-white/35' : 'bg-[#26a69a]'}`} />
            {loading ? 'Loading' : 'Live'}
          </span>
        </div>

        <div className={`mt-4 flex flex-wrap gap-2 rounded-sm bg-[#020202] p-2 ${SUBPANEL_FRAME}`}>
          {TIMEFRAMES.map((timeframe) => {
            const isActive = `${timeframe.interval}:${timeframe.period}` === activeKey;
            return (
              <button
                key={`${timeframe.interval}-${timeframe.period}`}
                type="button"
                onClick={() => onTimeframeChange(timeframe.interval, timeframe.period)}
                className={[
                  'rounded-sm border px-3 py-1.5 font-mono text-xs uppercase tracking-[0.25em] transition-all duration-200',
                  isActive
                    ? 'border-[#26a69a]/60 bg-[#050505] text-white shadow-[0_0_0_1px_rgba(38,166,154,0.25)]'
                    : 'border-[#1a1a1a] bg-[#050505] text-white hover:border-[#262626] hover:text-white',
                ].join(' ')}
                aria-pressed={isActive}
              >
                {timeframe.label}
              </button>
            );
          })}

          <button
            type="button"
            className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-3 py-1.5 font-mono text-xs uppercase tracking-[0.25em] text-white transition hover:border-[#262626]"
            onClick={() => setIndicators((current) => ({ ...current, volume: !current.volume }))}
          >
            Volume
          </button>
          <button
            type="button"
            className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-3 py-1.5 font-mono text-xs uppercase tracking-[0.25em] text-white transition hover:border-[#262626]"
            onClick={() => setIndicators((current) => ({ ...current, rsi: !current.rsi }))}
          >
            RSI
          </button>
          <button
            type="button"
            className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-3 py-1.5 font-mono text-xs uppercase tracking-[0.25em] text-white transition hover:border-[#262626]"
            onClick={() => setIndicators((current) => ({ ...current, macd: !current.macd }))}
          >
            MACD
          </button>
        </div>
      </div>

      <div className="relative flex min-h-0 flex-1 flex-col">
        <div className={`relative h-[420px] min-h-[420px] border-b ${SUBPANEL_FRAME}`}>
          <div className="absolute left-3 top-3 z-20 rounded-sm border border-[#1a1a1a] bg-[#050505]/90 px-3 py-2 font-mono text-xs text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
            {formatOhlc(hoverOhlc)}
          </div>
          <div ref={containerRef} className="absolute inset-0" />
          {loading ? (
            <div className="absolute inset-0 z-10 flex items-center justify-center bg-[#000000]/65 backdrop-blur-[4px]">
              <div className="rounded-sm border border-[#1a1a1a] bg-[#050505]/95 px-4 py-2 font-mono text-sm text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
                Loading {ticker} data...
              </div>
            </div>
          ) : null}
        </div>

        {indicators.volume ? (
          <div className={`border-b px-3 py-2 ${SUBPANEL_FRAME}`}>
            <p className="mb-2 text-[11px] uppercase tracking-[0.3em] text-white">Volume</p>
            <div ref={volumeContainerRef} className="h-[110px]" />
          </div>
        ) : null}

        {indicators.rsi ? (
          <div className={`border-b px-3 py-2 ${SUBPANEL_FRAME}`}>
            <p className="mb-2 text-[11px] uppercase tracking-[0.3em] text-white">RSI</p>
            <div ref={rsiContainerRef} className="h-[110px]" />
          </div>
        ) : null}

        {indicators.macd ? (
          <div className={`px-3 py-2 ${SUBPANEL_FRAME}`}>
            <p className="mb-2 text-[11px] uppercase tracking-[0.3em] text-white">MACD</p>
            <div ref={macdContainerRef} className="h-[130px]" />
          </div>
        ) : null}
      </div>
    </section>
  );
}
