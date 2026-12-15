export type Direction = 'UP' | 'DOWN' | 'BULLISH' | 'BEARISH' | 'FLAT';
export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH';

export interface MarketMetric {
  label: string;
  value: number;
  change_pct: number;
  unit: string;
  trend: 'up' | 'down' | 'flat';
}

export interface NewsItem {
  title: string;
  source: string;
  category: string;
  sentiment: number;
  impact: number;
  published_at: string;
  summary?: string | null;
  url?: string | null;
}

export interface LiveNewsItem {
  id: string;
  timestamp: string;
  headline: string;
  source: string;
  sentiment_score: number;
}

export interface FeatureSnapshot {
  market_score: number;
  global_score: number;
  news_score: number;
  forex_score: number;
  commodity_score: number;
  final_score: number;
  gap_pct: number;
  volatility_score: number;
  reason_terms: string[];
}

export interface SentimentSnapshot {
  market_sentiment_index: number;
  global_sentiment_index: number;
  sector_sentiment_index: number;
  shock_score: number;
  headlines: NewsItem[];
}

export interface PredictionSnapshot {
  timestamp: string;
  direction: Direction;
  expected_move_pct: number;
  expected_move_points?: number;
  gap_prediction?: {
    direction: string;
    expected_points: number;
  };
  confidence: number;
  risk_level: RiskLevel;
  final_score: number;
  reasons: string[];
  what_changed: string[];
  feature_snapshot: FeatureSnapshot;
  sentiment_snapshot: SentimentSnapshot;
}

export interface MarketSnapshot {
  timestamp: string;
  source: string;
  metrics: MarketMetric[];
  candles: Array<{
    time: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
  }>;
  notes: string[];
}

export interface DashboardSnapshot {
  timestamp: string;
  market: MarketSnapshot;
  sentiment: SentimentSnapshot;
  prediction: PredictionSnapshot;
}
