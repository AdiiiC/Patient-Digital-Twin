import { useState, useEffect } from 'react';
import { Shield, AlertTriangle, Dna, Pill } from 'lucide-react';
import { analyzeTwin } from '../api/client';
import { titleCase, prettyFactor } from '../utils/labels';

export default function RisksPage() {
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    analyzeTwin('PT-001')
      .then(({ data }) => setAnalysis(data))
      .catch(() => setError('Unable to run the risk models. Confirm the analysis service is reachable.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return (
    <div className="loading-container"><div className="loading-spinner" /><div className="loading-text">Running risk models...</div></div>
  );

  if (error) return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Risk Analysis</h2>
      </div>
      <div className="card" style={{ borderColor: 'var(--accent-red)' }}>
        <div className="card-title" style={{ color: 'var(--accent-red)', marginBottom: 8 }}>Models unavailable</div>
        <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{error}</div>
      </div>
    </div>
  );

  const risks = analysis?.risk_scores || [];
  const interactions = analysis?.drug_interactions || [];
  const comorbidities = analysis?.comorbidity_risks || [];

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Risk Analysis</h2>
        <p>Multi-model ensemble: cardiac, sepsis, readmission + GNN comorbidity propagation + pharmacogenomics</p>
      </div>

      {/* Risk Score Cards */}
      <div className="grid-3" style={{ marginBottom: 24 }}>
        {risks.map((risk, i) => (
          <div key={i} className="card">
            <div className="card-header">
              <span className="card-title">
                <Shield size={14} /> {titleCase(risk.risk_type)}
              </span>
              <span className={`badge ${risk.score > 0.7 ? 'badge-critical' : risk.score > 0.4 ? 'badge-high' : 'badge-low'}`}>
                {risk.model_version}
              </span>
            </div>

            {/* Circular gauge */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
              <div style={{ position: 'relative', width: 80, height: 80 }}>
                <svg width="80" height="80" viewBox="0 0 80 80">
                  <circle cx="40" cy="40" r="34" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="8" />
                  <circle
                    cx="40" cy="40" r="34" fill="none"
                    stroke={risk.score > 0.7 ? '#d0685a' : risk.score > 0.4 ? '#cf9a4c' : '#5aa17f'}
                    strokeWidth="8"
                    strokeDasharray={`${risk.score * 213.6} 213.6`}
                    strokeLinecap="round"
                    transform="rotate(-90 40 40)"
                    style={{ transition: 'stroke-dasharray 1.5s ease' }}
                  />
                </svg>
                <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 18, fontWeight: 700 }}>
                  {(risk.score * 100).toFixed(0)}%
                </div>
              </div>
              <div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 4 }}>Confidence: {(risk.confidence * 100).toFixed(0)}%</div>
                {risk.contributing_factors?.slice(0, 3).map((f, j) => (
                  <div key={j} style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 2 }}>
                    &bull; {prettyFactor(f.factor)} (+{f.contribution?.toFixed(2)})
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Drug Interactions & Comorbidity */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <span className="card-title"><Pill size={14} /> Drug Interactions & PGx Alerts</span>
            <span className="badge badge-high">{interactions.length} found</span>
          </div>
          {interactions.map((ix, i) => (
            <div key={i} className="alert-item">
              <div className={`alert-dot ${ix.severity === 'high' ? 'critical' : 'medium'}`} />
              <div>
                <div className="alert-message">
                  {ix.drug_a ? `${ix.drug_a} + ${ix.drug_b}` : `${ix.gene} (${ix.variant}) → ${ix.drug}`}
                </div>
                <div className="alert-type">{ix.effect}</div>
              </div>
            </div>
          ))}
        </div>

        <div className="card">
          <div className="card-header">
            <span className="card-title"><Dna size={14} /> Comorbidity Risk Propagation (GNN)</span>
          </div>
          {comorbidities.slice(0, 6).map((c, i) => (
            <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 0', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: 13 }}>{c.condition?.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}</span>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div style={{ width: 60, height: 4, background: 'var(--bg-secondary)', borderRadius: 2, overflow: 'hidden' }}>
                  <div style={{ width: `${c.risk_score * 100}%`, height: '100%', background: 'var(--accent-purple)', borderRadius: 2 }} />
                </div>
                <span style={{ fontSize: 11, color: 'var(--text-muted)', width: 35 }}>{(c.risk_score * 100).toFixed(0)}%</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
