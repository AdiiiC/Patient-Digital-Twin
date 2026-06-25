import { useState, useEffect } from 'react';
import { Activity, AlertTriangle, Shield, Brain, Zap } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { getPatients, analyzeTwin } from '../api/client';

export default function DashboardPage() {
  const [patients, setPatients] = useState([]);
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getPatients().then(({ data }) => {
      setPatients(data);
      if (data.length > 0) setSelectedPatient(data[0].patient_id);
    });
  }, []);

  useEffect(() => {
    if (!selectedPatient) return;
    setLoading(true);
    analyzeTwin(selectedPatient)
      .then(({ data }) => setAnalysis(data))
      .catch(() => setAnalysis(null))
      .finally(() => setLoading(false));
  }, [selectedPatient]);

  const criticalAlerts = analysis?.alerts?.filter(a => a.severity === 'critical') || [];
  const highAlerts = analysis?.alerts?.filter(a => a.severity === 'high') || [];
  const risks = analysis?.risk_scores || [];

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Patient Digital Twin</h2>
        <p>Multi-agent AI health intelligence with real-time risk assessment</p>
      </div>

      {/* Patient Selector */}
      <div className="patient-selector">
        {patients.map(p => (
          <div
            key={p.patient_id}
            className={`patient-card ${selectedPatient === p.patient_id ? 'selected' : ''}`}
            onClick={() => setSelectedPatient(p.patient_id)}
          >
            <div className="name">{p.name}</div>
            <div className="meta">{p.age}y, {p.sex} &bull; {p.patient_id}</div>
            <div className="conditions">
              {p.conditions.slice(0, 3).map(c => (
                <span key={c} className="condition-tag">{c.replace(/_/g, ' ')}</span>
              ))}
            </div>
          </div>
        ))}
      </div>

      {loading ? (
        <div className="loading-container">
          <div className="loading-spinner" />
          <div className="loading-text">Agents analyzing patient twin...</div>
        </div>
      ) : analysis ? (
        <>
          {/* Metrics Row */}
          <div className="grid-4" style={{ marginBottom: 24 }}>
            <div className="metric-card">
              <div className="metric-label">Critical Alerts</div>
              <div className={`metric-value ${criticalAlerts.length > 0 ? 'critical' : 'good'}`}>
                {criticalAlerts.length}
              </div>
              <div className="metric-change">Real-time detection</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">High Priority</div>
              <div className={`metric-value ${highAlerts.length > 2 ? 'warning' : 'info'}`}>
                {highAlerts.length}
              </div>
              <div className="metric-change">Needs attention</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Risk Score (Max)</div>
              <div className={`metric-value ${Math.max(...risks.map(r => r.score || 0)) > 0.6 ? 'critical' : 'good'}`}>
                {(Math.max(...risks.map(r => r.score || 0)) * 100).toFixed(0)}%
              </div>
              <div className="metric-change">Across all models</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Agent Steps</div>
              <div className="metric-value info">{analysis.agent_messages?.length || 0}</div>
              <div className="metric-change">Pipeline stages</div>
            </div>
          </div>

          {/* Main Grid */}
          <div className="grid-2" style={{ marginBottom: 24 }}>
            {/* Alerts Panel */}
            <div className="card">
              <div className="card-header">
                <span className="card-title"><AlertTriangle size={14} /> Active Alerts</span>
                <span className="badge badge-critical">{analysis.alerts?.length} total</span>
              </div>
              <div style={{ maxHeight: 300, overflowY: 'auto' }}>
                {analysis.alerts?.slice(0, 8).map((alert, i) => (
                  <div key={i} className="alert-item">
                    <div className={`alert-dot ${alert.severity}`} />
                    <div>
                      <div className="alert-message">{alert.message}</div>
                      <div className="alert-type">{alert.alert_type?.replace(/_/g, ' ')}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Risk Scores */}
            <div className="card">
              <div className="card-header">
                <span className="card-title"><Shield size={14} /> Risk Dashboard</span>
              </div>
              {risks.map((risk, i) => (
                <div key={i} style={{ marginBottom: 16 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <span style={{ fontSize: 13, fontWeight: 500 }}>
                      {risk.risk_type?.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                    </span>
                    <span className={`badge ${risk.score > 0.7 ? 'badge-critical' : risk.score > 0.4 ? 'badge-high' : 'badge-low'}`}>
                      {(risk.score * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div style={{ height: 6, background: 'var(--bg-secondary)', borderRadius: 3, overflow: 'hidden' }}>
                    <div style={{
                      height: '100%',
                      width: `${risk.score * 100}%`,
                      background: risk.score > 0.7 ? 'var(--accent-red)' : risk.score > 0.4 ? 'var(--accent-orange)' : 'var(--accent-green)',
                      borderRadius: 3,
                      transition: 'width 1s ease',
                    }} />
                  </div>
                  {risk.contributing_factors?.slice(0, 2).map((f, j) => (
                    <div key={j} style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
                      &bull; {f.factor?.replace(/_/g, ' ')}
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </div>

          {/* Clinical Reasoning */}
          <div className="clinical-reasoning-card">
            <div className="clinical-reasoning-header">
              <div className="clinical-reasoning-icon">
                <Brain size={18} />
              </div>
              <div>
                <div className="clinical-reasoning-title">Clinical Reasoning</div>
                <div className="clinical-reasoning-subtitle">AI Agent Analysis</div>
              </div>
            </div>
            <div className="clinical-reasoning-body">
              <ReactMarkdown>{analysis.clinical_reasoning || 'No analysis available'}</ReactMarkdown>
            </div>
            {analysis.evidence_sources?.length > 0 && (
              <div className="clinical-reasoning-sources">
                <div className="clinical-reasoning-sources-label">Evidence Sources</div>
                <div className="clinical-reasoning-sources-list">
                  {analysis.evidence_sources.map((src, i) => (
                    <span key={i} className="badge badge-medium">{src}</span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Agent Pipeline Log */}
          <div className="card">
            <div className="card-header">
              <span className="card-title"><Zap size={14} /> Agent Pipeline Execution</span>
            </div>
            <div style={{ fontFamily: 'monospace', fontSize: 12 }}>
              {analysis.agent_messages?.map((msg, i) => (
                <div key={i} style={{ padding: '4px 0', color: 'var(--text-secondary)', borderBottom: '1px solid var(--border-color)' }}>
                  <span style={{ color: 'var(--accent-cyan)' }}>Step {i + 1}:</span> {msg}
                </div>
              ))}
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
