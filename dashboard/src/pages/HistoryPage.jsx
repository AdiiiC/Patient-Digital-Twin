import { useState, useEffect, useCallback } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { History, Play } from 'lucide-react';
import { getPatients, getHistory, analyzeTwin } from '../api/client';

const RISK_COLORS = { cardiac: '#d0685a', sepsis: '#cf9a4c', readmission_30day: '#5b8fb0' };

function LegendSwatch({ color, label }) {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'var(--text-secondary)' }}>
      <span style={{ width: 10, height: 10, borderRadius: 2, background: color }} />
      {label}
    </span>
  );
}

export default function HistoryPage() {
  const [patients, setPatients] = useState([]);
  const [selected, setSelected] = useState('');
  const [runs, setRuns] = useState([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    getPatients()
      .then(({ data }) => {
        setPatients(data);
        if (data.length > 0) setSelected(data[0].patient_id);
      })
      .catch(() => setError('Unable to load the patient roster. Confirm the API is reachable.'));
  }, []);

  const loadHistory = useCallback((id) => {
    if (!id) return;
    getHistory(id)
      .then(({ data }) => setRuns(data.runs || []))
      .catch(() => setError('Unable to load run history for this patient.'));
  }, []);

  useEffect(() => {
    setError(null);
    setRuns([]);
    loadHistory(selected);
  }, [selected, loadHistory]);

  const handleRun = () => {
    if (!selected) return;
    setRunning(true);
    setError(null);
    analyzeTwin(selected)
      .then(() => loadHistory(selected))
      .catch(() => setError('Unable to run a new analysis for this patient.'))
      .finally(() => setRunning(false));
  };

  const chartData = runs.map((run, i) => ({
    run: `#${i + 1}`,
    cardiac: run.risk_scores?.cardiac ?? null,
    sepsis: run.risk_scores?.sepsis ?? null,
    readmission_30day: run.risk_scores?.readmission_30day ?? null,
    alerts: run.alert_total ?? 0,
  }));

  return (
    <div className="animate-fade-in">
      <div className="page-header page-header-row">
        <div>
          <h2>Risk Trend Timeline</h2>
          <p>Track how a patient's risk profile evolves across repeated analyses</p>
        </div>
        <button className="btn btn-primary" onClick={handleRun} disabled={!selected || running}>
          <Play size={16} />
          {running ? 'Running analysis...' : 'Run analysis'}
        </button>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="field" style={{ maxWidth: 320 }}>
          <label>Patient</label>
          <select value={selected} onChange={(e) => setSelected(e.target.value)}>
            {patients.map((p) => (
              <option key={p.patient_id} value={p.patient_id}>
                {p.name} ({p.patient_id})
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="card" style={{ borderColor: 'var(--accent-red)', marginBottom: 20 }}>
          <div className="card-title" style={{ color: 'var(--accent-red)', marginBottom: 8 }}>History unavailable</div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{error}</div>
        </div>
      )}

      {runs.length === 0 ? (
        <div className="card">
          <div className="card-header">
            <span className="card-title"><History size={14} /> No runs yet</span>
          </div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
            Run an analysis to start building this patient's risk timeline.
          </div>
        </div>
      ) : (
        <>
          <div className="card" style={{ marginBottom: 20 }}>
            <div className="card-header">
              <span className="card-title"><History size={14} /> Risk Scores Across Runs</span>
              <div style={{ display: 'flex', gap: 14 }}>
                <LegendSwatch color={RISK_COLORS.cardiac} label="Cardiac" />
                <LegendSwatch color={RISK_COLORS.sepsis} label="Sepsis" />
                <LegendSwatch color={RISK_COLORS.readmission_30day} label="Readmission" />
              </div>
            </div>
            <div className="chart-container">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="run" tick={{ fontSize: 11, fill: '#6a7075' }} />
                  <YAxis domain={[0, 1]} tick={{ fontSize: 11, fill: '#6a7075' }} />
                  <Tooltip contentStyle={{ background: '#171a1d', border: '1px solid rgba(255,255,255,0.13)', borderRadius: 8, fontSize: 12 }} />
                  <Line type="monotone" dataKey="cardiac" stroke={RISK_COLORS.cardiac} strokeWidth={2} dot={{ r: 3 }} connectNulls />
                  <Line type="monotone" dataKey="sepsis" stroke={RISK_COLORS.sepsis} strokeWidth={2} dot={{ r: 3 }} connectNulls />
                  <Line type="monotone" dataKey="readmission_30day" stroke={RISK_COLORS.readmission_30day} strokeWidth={2} dot={{ r: 3 }} connectNulls />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <span className="card-title"><History size={14} /> Run Log</span>
              <span className="badge badge-medium">{runs.length} runs</span>
            </div>
            {runs.map((run, i) => (
              <div key={i} className="timeline-row">
                <span className="stamp">#{i + 1} · {new Date(run.timestamp).toLocaleString()}</span>
                <span style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
                  <span className={`badge ${run.alert_critical > 0 ? 'badge-critical' : 'badge-low'}`}>
                    {run.alert_critical} critical
                  </span>
                  <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{run.alert_total} alerts</span>
                </span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
