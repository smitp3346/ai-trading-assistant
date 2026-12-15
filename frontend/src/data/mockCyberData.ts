export const cyberMenu = [
  { label: 'Dashboard', active: true },
  { label: 'Market', active: false },
  { label: 'AI Assistant', active: false },
  { label: 'Portfolio', active: false },
  { label: 'Analytics', active: false },
  { label: 'Orders', active: false },
  { label: 'Alerts', active: false },
] as const;

export const tickerAssets = [
  { symbol: 'BTC', price: '61,842.21', change: '+2.41%' },
  { symbol: 'ETH', price: '3,412.88', change: '+1.12%' },
  { symbol: 'BNB', price: '702.15', change: '-0.38%' },
] as const;
