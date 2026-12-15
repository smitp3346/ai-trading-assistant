import type { DashboardSnapshot, LiveNewsItem, MarketSnapshot, PredictionSnapshot, SentimentSnapshot } from './types';

const baseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

export async function authenticatedFetch(input: RequestInfo | URL, init: RequestInit = {}) {
  const headers = new Headers(init.headers ?? {});

  if (!headers.has('Accept')) {
    headers.set('Accept', 'application/json');
  }

  return fetch(input, { ...init, headers });
}

export async function fetchDashboard(): Promise<DashboardSnapshot> {
  const response = await authenticatedFetch(`${baseUrl}/dashboard`);
  if (!response.ok) {
    throw new Error(`Dashboard request failed: ${response.status}`);
  }
  return response.json();
}

export async function fetchMarketData(): Promise<MarketSnapshot> {
  const response = await authenticatedFetch(`${baseUrl}/market-data`);
  if (!response.ok) {
    throw new Error(`Market request failed: ${response.status}`);
  }
  return response.json();
}

export async function fetchSentiment(): Promise<SentimentSnapshot> {
  const response = await authenticatedFetch(`${baseUrl}/news-sentiment`);
  if (!response.ok) {
    throw new Error(`Sentiment request failed: ${response.status}`);
  }
  return response.json();
}

export async function fetchPrediction(): Promise<PredictionSnapshot> {
  const response = await authenticatedFetch(`${baseUrl}/prediction`);
  if (!response.ok) {
    throw new Error(`Prediction request failed: ${response.status}`);
  }
  return response.json();
}

export async function fetchLiveNews(): Promise<LiveNewsItem[]> {
  const response = await authenticatedFetch(`${baseUrl}/api/live-news`);
  if (!response.ok) {
    throw new Error(`Live news request failed: ${response.status}`);
  }
  return response.json();
}

export function getBaseUrl() {
  return baseUrl;
}
