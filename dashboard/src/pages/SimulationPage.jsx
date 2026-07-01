import { useState } from 'react';
import { Beaker, Sparkles, TrendingDown, AlertTriangle } from 'lucide-react';
import { simulateScenario } from '../api/client';

const SCENARIO_SUGGESTIONS = [
  'Add metformin 1000mg daily',
  'Discontinue warfarin',
  'Switch to prasugrel from clopidogrel',
  'Add atorvastatin 40mg',
  'Start insulin glargine 10 units',
  'Reduce lisinopril to 5mg',
];

export default function SimulationPage() {
  const [scenario, setScenario] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSimulate = async (s) => {
    const input = s || scenario;
    if (!input.trim()) return;
    setLoading(true);
    setResult(null);
    setError(null);
    try {
      const { data } = await simulateScenario('PT-001', input);
      setResult(data);
    } catch {
      setError('The simulation could not be completed. Confirm the inference service is reachable.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>What-If Simulator</h2>
        <p>Simulate treatment changes on the digital twin and predict outcomes using counterfactual inference</p>
      </div>

      {/* Input */}
      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-header">
          <span className="card-title"><Beaker size={14} /> Describe a Scenario</span>
        </div>
        <div className="sim-input">
          <input
            type="text"
            value={scenario}
            onChange={(e) => setScenario(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSimulate()}
            placeholder="e.g., Add metformin 1000mg daily..."
          />
          <button className="btn btn-primary" onClick={() => handleSimulate()} disabled={loading}>
            <Sparkles size={16} />
            {loading ? 'Simulating...' : 'Simulate'}
          </button>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 12 }}>
          {SCENARIO_SUGGESTIONS.map(s => (
            <button
              key={s}
              className="btn btn-ghost"
              style={{ fontSize: 12, padding: '6px 12px' }}
              onClick={() => { setScenario(s); handleSimulate(s); }}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {/* Result */}
      {error && (
        <div className="card" style={{ borderColor: 'var(--accent-red)', marginBottom: 24 }}>
          <div className="card-title" style={{ color: 'var(--accent-red)', marginBottom: 8 }}>Simulation failed</div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{error}</div>
        </div>
      )}

      {result && (
        <div className="grid-2 animate-fade-in">
          <div className="card">
            <div className="card-header">
              <span className="card-title"><TrendingDown size={14} /> Predicted Outcome</span>
            </div>

            <div style={{ marginBottom: 16 }}>
              <div className="metric-label">Scenario</div>
              <div style={{ fontSize: 15, fontWeight: 600, color: 'var(--accent-blue)' }}>
                {result.scenario}
              </div>
            </div>

            <div className="grid-2" style={{ gap: 12 }}>
              <div className="metric-card">
                <div className="metric-label">Risk Change</div>
                <div className={`metric-value ${result.predicted_outcome.risk_change < 0 ? 'good' : 'critical'}`} style={{ fontSize: 22 }}>
                  {result.predicted_outcome.risk_change > 0 ? '+' : ''}{(result.predicted_outcome.risk_change * 100).toFixed(0)}%
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Confidence</div>
                <div className="metric-value info" style={{ fontSize: 22 }}>
                  {(result.predicted_outcome.confidence * 100).toFixed(0)}%
                </div>
              </div>
            </div>

            <div style={{ marginTop: 16, padding: 12, background: 'var(--bg-glass)', borderRadius: 'var(--radius-xs)', border: '1px solid var(--border-color)' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 6 }}>Expected Benefit</div>
              <div style={{ fontSize: 14, color: 'var(--accent-green)' }}>{result.predicted_outcome.estimated_benefit}</div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <span className="card-title"><AlertTriangle size={14} /> Side Effects & Reasoning</span>
            </div>

            <div style={{ marginBottom: 16 }}>
              <div className="metric-label">Potential Side Effects</div>
              {result.predicted_outcome.side_effects?.map((se, i) => (
                <div key={i} className="alert-item" style={{ marginTop: 8 }}>
                  <div className="alert-dot high" />
                  <div className="alert-message">{se}</div>
                </div>
              ))}
            </div>

            <div style={{ marginTop: 16, padding: 12, background: 'var(--bg-glass)', borderRadius: 'var(--radius-xs)', border: '1px solid var(--border-color)' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 6 }}>AI Reasoning</div>
              <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{result.reasoning}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
