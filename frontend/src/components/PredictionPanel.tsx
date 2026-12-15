import { memo } from 'react';
import type { PredictionSnapshot } from '../lib/types';

function tone(value: number) {
  return value >= 0 ? 'text-[#26a69a]' : 'text-[#ef5350]';
}

interface PredictionPanelProps {
  prediction: PredictionSnapshot;
}

function PredictionPanelBase({ prediction }: PredictionPanelProps) {
  return (
    <div className="min-h-0 max-h-[calc(100vh-12rem)] space-y-2 overflow-y-auto pr-2">
      <div className="grid gap-2 sm:grid-cols-2">
        <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-2.5 py-2 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
          <p className="text-[11px] uppercase tracking-[0.22em] text-white">Direction</p>
          <p
            className={`mt-2 font-mono text-lg ${
              prediction.direction === 'UP' || prediction.direction === 'BULLISH'
                ? 'text-[#26a69a]'
                : prediction.direction === 'DOWN' || prediction.direction === 'BEARISH'
                  ? 'text-[#ef5350]'
                  : 'text-sky-300'
            }`}
          >
            {prediction.direction}
          </p>
        </div>
        <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-2.5 py-2 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
          <p className="text-[11px] uppercase tracking-[0.22em] text-white">Expected Move</p>
          <p className={`mt-2 font-mono text-lg ${tone(prediction.expected_move_pct)}`}>
            {prediction.expected_move_pct >= 0 ? '+' : ''}
            {prediction.expected_move_pct.toFixed(2)}%
          </p>
        </div>
      </div>

      <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-2.5 py-2 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <p className="text-[11px] uppercase tracking-[0.22em] text-white">Exact Target</p>
        <p className={`mt-1 font-mono text-2xl font-bold ${tone(prediction.expected_move_points ?? 0)}`}>
          {prediction.expected_move_points == null
            ? '--'
            : `${prediction.expected_move_points >= 0 ? '+' : ''}${prediction.expected_move_points.toFixed(2)} pts`}
        </p>
        <p className="mt-1 text-[10px] uppercase tracking-[0.16em] text-white/50">GIFT Nifty lead adjusted</p>
      </div>

      <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-2.5 py-2 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <div className="flex items-center justify-between">
          <span className="text-[11px] uppercase tracking-[0.22em] text-white">Confidence</span>
          <span className={`font-mono text-sm ${tone(prediction.confidence)}`}>{prediction.confidence}%</span>
        </div>
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[#111111]">
          <div className="h-full rounded-full bg-[#26a69a]" style={{ width: `${Math.max(6, Math.min(100, prediction.confidence))}%` }} />
        </div>
      </div>

      <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-2.5 py-2 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <div className="flex items-center justify-between">
          <span className="text-[11px] uppercase tracking-[0.22em] text-white">Risk</span>
          <span
            className={`font-mono text-sm ${
              prediction.risk_level === 'HIGH'
                ? 'text-[#ef5350]'
                : prediction.risk_level === 'MEDIUM'
                  ? 'text-amber-300'
                  : 'text-[#26a69a]'
            }`}
          >
            {prediction.risk_level}
          </span>
        </div>
      </div>

      <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-2.5 py-2 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <p className="text-[11px] uppercase tracking-[0.22em] text-white">Final Score</p>
        <p className={`mt-2 font-mono text-lg ${tone(prediction.final_score)}`}>{prediction.final_score.toFixed(3)}</p>
      </div>

      <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-2.5 py-2 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <p className="text-[11px] uppercase tracking-[0.22em] text-white">Reasoning</p>
        <ul className="mt-1 space-y-1">
          {prediction.reasons.slice(0, 4).map((reason) => (
            <li key={reason} className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-3 py-2 text-sm text-white/85">
              {reason}
            </li>
          ))}
        </ul>
      </div>

      <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-3 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <p className="text-[11px] uppercase tracking-[0.22em] text-white">What changed</p>
        <ul className="mt-1 space-y-1">
          {prediction.what_changed.map((change) => (
            <li key={change} className="rounded-sm border border-[#1a1a1a] bg-[#050505] px-3 py-2 text-sm text-white/80">
              {change}
            </li>
          ))}
        </ul>
      </div>

      <hr className="my-4 border-gray-800" />
      <div className="rounded-sm border border-[#1a1a1a] bg-[#020202] px-2.5 py-3 shadow-[inset_0_0_0_1px_rgba(255,255,255,0.03)]">
        <p className="text-[11px] uppercase tracking-[0.22em] text-white">Pre-Market / Gap Prediction</p>
        <div className="mt-2 flex items-end justify-between gap-2">
          <p
            className={`font-mono text-xl font-bold ${
              prediction.gap_prediction?.direction === 'GAP UP'
                ? 'text-[#26a69a]'
                : prediction.gap_prediction?.direction === 'GAP DOWN'
                  ? 'text-[#ef5350]'
                  : 'text-sky-300'
            }`}
          >
            {prediction.gap_prediction?.direction ?? 'FLAT'}
          </p>
          <p
            className={`font-mono text-lg font-semibold ${tone(prediction.gap_prediction?.expected_points ?? 0)}`}
          >
            TARGET: {prediction.gap_prediction == null
              ? '--'
              : `${prediction.gap_prediction.expected_points >= 0 ? '+' : ''}${prediction.gap_prediction.expected_points.toFixed(2)} POINTS`}
          </p>
        </div>
      </div>
    </div>
  );
}

export const PredictionPanel = memo(PredictionPanelBase);
