import { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart } from 'recharts';
import { Activity, TrendingUp } from 'lucide-react';
import { getVitals } from '../api/client';

const VITAL_CONFIG = {
  heart_rate: { label: 'Heart Rate', unit: 'bpm', color: '#f87171', domain: [50, 130] },
  systolic_bp: { label: 'Systolic BP', unit: 'mmHg', color: '#38bdf8', domain: [70, 160] },
  spo2: { label: 'SpO2', unit: '%', color: '#34d399', domain: [85, 100] },
  temperature: { label: 'Temperature', unit: '\u00B0C', color: '#fb923c', domain: [35, 40] },
  respiratory_rate: { label: 'Resp. Rate', unit: '/min', color: '#a78bfa', domain: [10, 35] },
  glucose: { label: 'Glucose', unit: 'mg/dL', color: '#22d3ee', domain: [60, 200] },
};

export default function VitalsPage() {
  const [vitals, setVitals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedVital, setSelectedVital] = useState('heart_rate');

  useEffect(() => {
    setLoading(true);
    getVitals('PT-001', 48)
      .then(({ data }) => {
        const formatted = data.vitals.map((v, i) => ({
          ...v,
          index: i,
          time: new Date(v.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        }));
        setVitals(formatted);
      })
      .finally(() => setLoading(false));
  }, []);

  const config = VITAL_CONFIG[selectedVital];
  const latest = vitals[vitals.length - 1];

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Real-Time Vitals Stream</h2>
        <p>Simulated 1Hz patient monitoring with streaming anomaly detection (Kafka + Flink pipeline)</p>
      </div>

      {/* Vital selector tabs */}
      <div className="tabs">
        {Object.entries(VITAL_CONFIG).map(([key, cfg]) => (
          <button
            key={key}
            className={`tab ${selectedVital === key ? 'active' : ''}`}
            onClick={() => setSelectedVital(key)}
          >
            {cfg.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="loading-container">
          <div className="loading-spinner" />
          <div className="loading-text">Loading vitals stream...</div>
        </div>
      ) : (
        <>
          {/* Latest values */}
          <div className="grid-3" style={{ marginBottom: 24 }}>
            {Object.entries(VITAL_CONFIG).map(([key, cfg]) => (
              <div key={key} className="metric-card">
                <div className="metric-label">{cfg.label}</div>
                <div className="metric-value" style={{ color: cfg.color, fontSize: 24 }}>
                  {latest?.[key]?.toFixed(1)} <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{cfg.unit}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Main chart */}
          <div className="card">
            <div className="card-header">
              <span className="card-title">
                <Activity size={14} /> {config.label} — 48hr Trend
              </span>
              <span className="badge badge-medium">{vitals.length} readings</span>
            </div>
            <div className="chart-container-lg">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={vitals.filter((_, i) => i % 3 === 0)}>
                  <defs>
                    <linearGradient id={`grad-${selectedVital}`} x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={config.color} stopOpacity={0.3} />
                      <stop offset="95%" stopColor={config.color} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis
                    dataKey="time"
                    tick={{ fontSize: 10, fill: '#64748b' }}
                    interval={Math.floor(vitals.length / 20)}
                  />
                  <YAxis
                    domain={config.domain}
                    tick={{ fontSize: 10, fill: '#64748b' }}
                  />
                  <Tooltip
                    contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, fontSize: 12 }}
                    labelStyle={{ color: '#94a3b8' }}
                  />
                  <Area
                    type="monotone"
                    dataKey={selectedVital}
                    stroke={config.color}
                    strokeWidth={2}
                    fill={`url(#grad-${selectedVital})`}
                    dot={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
