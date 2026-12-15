import { useEffect, useState } from 'react';
import { BrainCircuit, ShieldAlert, Target } from 'lucide-react';
import { authenticatedFetch } from '../lib/api';
import type { PredictionSnapshot } from '../lib/types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';
const WS_BASE_URL = API_BASE_URL.replace(/^http/, 'ws');

const emptyPrediction: PredictionSnapshot = {
     timestamp: new Date().toISOString(), direction: 'FLAT', expected_move_pct: 0, expected_move_points: 0,
  gap_prediction: { direction: 'FLAT', expected_points: 0 }, confidence: 0, risk_level: 'LOW', final_score: 0,
  reasons: [], what_changed: [],
  feature_snapshot: { market_score: 0.5, global_score: 0, news_score: 0.5, forex_score: 0.5, commodity_score: 0, final_score: 0, gap_pct: 0, volatility_score: 0, reason_terms: [] },
  sentiment_snapshot: { market_sentiment_index: 0, global_sentiment_index: 0, sector_sentiment_index: 0, shock_score: 0, headlines: [] },
};

function scoreTone(value: number) {
  return value >= 0.5 ? 'text-[#26a69a]' : 'text-[#ef5350]';
}

function signed(value: number, digits = 2) {
  return `${value >= 0 ? '+' : ''}${value.toFixed(digits)}`;
}
export function PredictionView() {
  const [prediction, setPrediction] = useState<PredictionSnapshot>(emptyPrediction);
  const [loading, setLoading] = useState(true);
  const [streamStatus, setStreamStatus] = useState('CONNECTING');

  useEffect(() => {
    let mounted = true;
    void authenticatedFetch(`${API_BASE_URL}/prediction`)
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error('Prediction request failed'))))
       .then((payload: PredictionSnapshot) => mounted && setPrediction(payload))
      .catch(() => undefined)
      .finally(() => mounted && setLoading(false));

    const socket = new WebSocket(`${WS_BASE_URL}/ws/market-stream`);
    socket.onopen = () => mounted && setStreamStatus('LIVE');
    socket.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data as string) as { type?: string; data?: PredictionSnapshot };
        if (payload.type === 'prediction_update' && payload.data) {
          setPrediction(payload.data);
          setLoading(false);
        }
      } catch {
        // Keep the last valid prediction visible when a packet is malformed.
      }
    };
    socket.onerror = () => mounted && setStreamStatus('ERROR');
    socket.onclose = () => mounted && setStreamStatus('RECONNECTING');

    return () => {
      mounted = false;
      socket.close();
    };
  }, []);

  const feature = prediction.feature_snapshot;
  const gap = prediction.gap_prediction;
  const bullish = prediction.direction === 'BULLISH' || prediction.direction === 'UP';
  const bearish = prediction.direction === 'BEARISH' || prediction.direction === 'DOWN';

  return (
    <section className="min-h-0 h-full overflow-y-auto pr-1">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1a1a1a] pb-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.35em] text-white/50">AI Trading Terminal</p>
          <h2 className="mt-1 text-2xl font-bold text-white md:text-3xl">Prediction Intelligence</h2>
          <p className="mt-1 text-sm text-white/55">Live intraday model and pre-market gap analysis</p>
        </div>
        <span className="font-mono text-xs uppercase tracking-[0.2em] text-white/60">
          <span className={`mr-2 inline-block h-2 w-2 rounded-full ${streamStatus === 'LIVE' ? 'bg-[#26a69a]' : 'bg-amber-300'}`} />
          {streamStatus}
        </span>
      </div>
      <div className="mt-4 grid gap-4 xl:grid-cols-[1.35fr_1fr]">
        <div className="rounded-sm border border-[#252525] bg-[#101010] p-4 md:p-5">
          <div className="flex items-start justify-between gap-4">
            <div><p className="text-xs uppercase tracking-[0.3em] text-white/50">NIFTY50 Main Signal</p><p className={`mt-2 text-4xl font-black md:text-6xl ${bullish ? 'text-[#26a69a]' : bearish ? 'text-[#ef5350]' : 'text-sky-300'}`}>{loading ? 'LOADING' : prediction.direction}</p></div>
            <BrainCircuit className="text-[#26a69a]" size={34} />
          </div>
          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            <div className="rounded-sm border border-[#252525] bg-[#050505] p-3"><p className="text-xs uppercase tracking-[0.25em] text-white/50">Expected Move</p><p className={`mt-1 font-mono text-2xl font-bold ${scoreTone(prediction.expected_move_pct >= 0 ? 1 : 0)}`}>{signed(prediction.expected_move_pct)}%</p></div>
            <div className="rounded-sm border border-[#252525] bg-[#050505] p-3"><p className="text-xs uppercase tracking-[0.25em] text-white/50">Exact Intraday Target</p><p className={`mt-1 font-mono text-2xl font-bold ${scoreTone((prediction.expected_move_points ?? 0) >= 0 ? 1 : 0)}`}>{signed(prediction.expected_move_points ?? 0)} pts</p></div>
          </div>
          </div>
          <div className="rounded-sm border border-[#252525] bg-[#101010] p-4 md:p-5">
          <div className="flex items-center gap-2"><ShieldAlert className="text-amber-300" size={20} /><h3 className="text-lg font-bold">Confidence & Risk</h3></div>
          <p className="mt-4 font-mono text-4xl font-bold text-[#26a69a]">{prediction.confidence.toFixed(0)}%</p>
          <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#252525]"><div className="h-full rounded-full bg-[#26a69a]" style={{ width: `${Math.max(3, Math.min(100, prediction.confidence))}%` }} /></div>
          <div className="mt-4 flex items-center justify-between border-t border-[#252525] pt-3"><span className="text-xs uppercase tracking-[0.25em] text-white/50">Risk Level</span><span className={`font-mono text-xl font-bold ${prediction.risk_level === 'HIGH' ? 'text-[#ef5350]' : prediction.risk_level === 'MEDIUM' ? 'text-amber-300' : 'text-[#26a69a]'}`}>{prediction.risk_level}</span></div>
        </div>
      </div>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {[['Market Score', feature.market_score], ['News Score', feature.news_score], ['Forex Score', feature.forex_score], ['Volatility', feature.volatility_score]].map(([label, value]) => (
          <div key={String(label)} className="rounded-sm border border-[#252525] bg-[#101010] p-4"><p className="text-xs uppercase tracking-[0.25em] text-white/50">{label}</p><p className={`mt-2 font-mono text-3xl font-bold ${scoreTone(Number(value))}`}>{Number(value).toFixed(3)}</p><div className="mt-3 h-1.5 rounded-full bg-[#252525]"><div className="h-full rounded-full bg-current" style={{ width: `${Math.max(2, Math.min(100, Number(value) * 100))}%` }} /></div></div>
        ))}
      </div>
      <div className="mt-4 rounded-sm border border-[#26a69a]/40 bg-[#101010] p-4 md:p-5">
        <div className="flex items-center gap-2"><Target className="text-[#26a69a]" size={20} /><h3 className="text-lg font-bold uppercase tracking-[0.12em]">Pre-Market / Gap Prediction</h3></div>
        <div className="mt-4 flex flex-wrap items-end justify-between gap-4"><div><p className="text-xs uppercase tracking-[0.25em] text-white/50">Opening Bias</p><p className={`mt-1 text-3xl font-black ${gap?.direction === 'GAP UP' ? 'text-[#26a69a]' : gap?.direction === 'GAP DOWN' ? 'text-[#ef5350]' : 'text-sky-300'}`}>{gap?.direction ?? 'CALCULATING'}</p></div><div><p className="text-xs uppercase tracking-[0.25em] text-white/50">Expected Opening Points</p><p className={`mt-1 font-mono text-3xl font-black ${scoreTone((gap?.expected_points ?? 0) >= 0 ? 1 : 0)}`}>{gap ? `${signed(gap.expected_points)} POINTS` : 'CALCULATING GAP DATA...'}</p></div></div>
      </div>
      <div className="mt-4 grid gap-3 xl:grid-cols-2">
        <div className="rounded-sm border border-[#252525] bg-[#101010] p-4"><h3 className="font-bold">Model Reasoning</h3><ul className="mt-3 space-y-1">{prediction.reasons.map((reason) => <li key={reason} className="border-l-2 border-[#26a69a] bg-[#050505] px-3 py-2 text-sm text-white/80">{reason}</li>)}</ul></div>
        <div className="rounded-sm border border-[#252525] bg-[#101010] p-4"><h3 className="font-bold">What Changed</h3><ul className="mt-3 space-y-1">{prediction.what_changed.map((change) => <li key={change} className="border-l-2 border-sky-300 bg-[#050505] px-3 py-2 text-sm text-white/80">{change}</li>)}</ul></div>
      </div>
    </section>
  );
}
