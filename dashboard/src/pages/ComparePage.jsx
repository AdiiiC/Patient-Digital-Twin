import { useState, useEffect } from 'react';
import { getPatients, analyzeTwin } from '../api/client';
import { titleCase } from '../utils/labels';

function PatientColumn({ patients, value, onChange, result, loading, error }) {
  return (
    <div className="card">
      <div className="field" style={{ marginBottom: 16 }}>
        <label>Patient</label>
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          <option value="">Select a patient</option>
          {patients.map((p) => (
            <option key={p.patient_id} value={p.patient_id}>
              {p.name} ({p.patient_id})
            </option>
          ))}
        </select>
      </div>

      {loading && <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Analyzing twin...</div>}

      {error && (
        <div style={{ fontSize: 13, color: 'var(--accent-red)' }}>{error}</div>
      )}

      {result && !loading && (
        <div>
          <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
            <div className="metric-card" style={{ flex: 1 }}>
              <div className="metric-label">Critical Alerts</div>
              <div className={`metric-value ${result.critical > 0 ? 'critical' : 'good'}`}>{result.critical}</div>
            </div>
            <div className="metric-card" style={{ flex: 1 }}>
              <div className="metric-label">Max Risk</div>
              <div className={`metric-value ${result.maxRisk > 0.6 ? 'critical' : 'good'}`}>
                {(result.maxRisk * 100).toFixed(0)}%
              </div>
            </div>
          </div>

          {result.risks.map((risk, i) => (
            <div key={i} style={{ marginBottom: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: 13 }}>
                <span>{titleCase(risk.risk_type)}</span>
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
                }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ComparePage() {
  const [patients, setPatients] = useState([]);
  const [rosterError, setRosterError] = useState(null);
  const [left, setLeft] = useState({ id: '', result: null, loading: false, error: null });
  const [right, setRight] = useState({ id: '', result: null, loading: false, error: null });

  useEffect(() => {
    getPatients()
      .then(({ data }) => setPatients(data))
      .catch(() => setRosterError('Unable to load the patient roster. Confirm the API is reachable.'));
  }, []);

  const runFor = (id, setSide) => {
    if (!id) {
      setSide({ id: '', result: null, loading: false, error: null });
      return;
    }
    setSide({ id, result: null, loading: true, error: null });
    analyzeTwin(id)
      .then(({ data }) => {
        const risks = data.risk_scores || [];
        setSide({
          id,
          loading: false,
          error: null,
          result: {
            risks,
            critical: (data.alerts || []).filter((a) => a.severity === 'critical').length,
            maxRisk: risks.reduce((m, r) => Math.max(m, r.score || 0), 0),
          },
        });
      })
      .catch(() => setSide({ id, result: null, loading: false, error: 'Unable to analyze this patient twin.' }));
  };

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Patient Comparison</h2>
        <p>Run two digital twins side by side to contrast risk profiles</p>
      </div>

      {rosterError && (
        <div className="card" style={{ borderColor: 'var(--accent-red)', marginBottom: 20 }}>
          <div className="card-title" style={{ color: 'var(--accent-red)', marginBottom: 8 }}>Roster unavailable</div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{rosterError}</div>
        </div>
      )}

      <div className="compare-grid">
        <PatientColumn
          patients={patients}
          value={left.id}
          onChange={(id) => runFor(id, setLeft)}
          result={left.result}
          loading={left.loading}
          error={left.error}
        />
        <PatientColumn
          patients={patients}
          value={right.id}
          onChange={(id) => runFor(id, setRight)}
          result={right.result}
          loading={right.loading}
          error={right.error}
        />
      </div>
    </div>
  );
}
