import { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { GitBranch, Shield, Lock, Zap } from 'lucide-react';
import { getFederatedStatus, triggerFederatedRound } from '../api/client';

export default function FederatedPage() {
  const [status, setStatus] = useState(null);
  const [training, setTraining] = useState(false);
  const [rounds, setRounds] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadStatus();
  }, []);

  const loadStatus = () => {
    getFederatedStatus()
      .then(({ data }) => {
        setStatus(data);
        if (data.convergence_trend) {
          setRounds(data.convergence_trend.map((auc, i) => ({ round: i + 1, auc: auc.toFixed(4) })));
        }
      })
      .catch(() => setError('Unable to reach the federated coordinator.'));
  };

  const handleTrainRound = async () => {
    setTraining(true);
    setError(null);
    try {
      const { data } = await triggerFederatedRound();
      setRounds(prev => [...prev, { round: prev.length + 1, auc: data.global_auc.toFixed(4) }]);
      loadStatus();
    } catch {
      setError('The training round could not be started. Confirm the coordinator is running.');
    } finally {
      setTraining(false);
    }
  };

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Federated Learning</h2>
        <p>Privacy-preserving multi-hospital training with FedAvg, Byzantine robustness, and differential privacy (DP-SGD)</p>
      </div>

      {/* Status Metrics */}
      <div className="grid-4" style={{ marginBottom: 24 }}>
        <div className="metric-card">
          <div className="metric-label">Training Rounds</div>
          <div className="metric-value info">{status?.total_rounds || 0}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Global AUC</div>
          <div className="metric-value good">{status?.final_global_auc?.toFixed(3) || '—'}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Privacy Budget</div>
          <div className={`metric-value ${(status?.privacy_budget_remaining || 10) < 3 ? 'warning' : 'good'}`}>
            {status?.privacy_budget_remaining?.toFixed(1) || '10.0'}
          </div>
          <div className="metric-change">of 10.0 epsilon remaining</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Poisoning Events</div>
          <div className={`metric-value ${(status?.poisoning_events || 0) > 0 ? 'critical' : 'good'}`}>
            {status?.poisoning_events || 0}
          </div>
          <div className="metric-change">Byzantine attacks detected</div>
        </div>
      </div>

      {/* Train Button */}
      <div style={{ marginBottom: 24 }}>
        <button className="btn btn-primary" onClick={handleTrainRound} disabled={training}>
          <Zap size={16} />
          {training ? 'Training Round in Progress...' : 'Trigger Federated Training Round'}
        </button>
      </div>

      {error && (
        <div className="card" style={{ borderColor: 'var(--accent-red)', marginBottom: 24 }}>
          <div className="card-title" style={{ color: 'var(--accent-red)', marginBottom: 8 }}>Coordinator error</div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{error}</div>
        </div>
      )}

      <div className="grid-2">
        {/* Convergence Chart */}
        <div className="card">
          <div className="card-header">
            <span className="card-title"><GitBranch size={14} /> Model Convergence (AUC)</span>
          </div>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={rounds}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="round" tick={{ fontSize: 11, fill: '#6a7075' }} />
                <YAxis domain={[0.5, 1.0]} tick={{ fontSize: 11, fill: '#6a7075' }} />
                <Tooltip contentStyle={{ background: '#171a1d', border: '1px solid rgba(255,255,255,0.13)', borderRadius: 8, fontSize: 12 }} />
                <Line type="monotone" dataKey="auc" stroke="#5aa17f" strokeWidth={2} dot={{ fill: '#5aa17f', r: 4 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Privacy & Security */}
        <div className="card">
          <div className="card-header">
            <span className="card-title"><Lock size={14} /> Privacy & Security</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: 13 }}>
                <span>Privacy Budget Consumed</span>
                <span>{status?.privacy_budget_spent?.toFixed(1) || 0} / 10.0</span>
              </div>
              <div style={{ height: 8, background: 'var(--bg-secondary)', borderRadius: 4, overflow: 'hidden' }}>
                <div style={{
                  width: `${((status?.privacy_budget_spent || 0) / 10) * 100}%`,
                  height: '100%',
                  background: (status?.privacy_budget_spent || 0) > 7 ? 'var(--accent-red)' : 'var(--accent-green)',
                  borderRadius: 4,
                  transition: 'width 0.5s ease',
                }} />
              </div>
            </div>

            <div className="alert-item">
              <div className="alert-dot medium" />
              <div>
                <div className="alert-message">Differential Privacy (DP-SGD)</div>
                <div className="alert-type">Gaussian noise added to aggregated gradients each round</div>
              </div>
            </div>

            <div className="alert-item">
              <div className="alert-dot medium" />
              <div>
                <div className="alert-message">Byzantine Robust Aggregation</div>
                <div className="alert-type">Trimmed mean rejects outlier client updates (poisoning defense)</div>
              </div>
            </div>

            <div className="alert-item">
              <div className="alert-dot medium" />
              <div>
                <div className="alert-message">Secure Gradient Exchange</div>
                <div className="alert-type">Only encrypted model deltas leave hospital premises</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
