import { useState, useEffect } from 'react';
import { Map, Wind, Thermometer, Building2, Activity } from 'lucide-react';
import { analyzeTwin } from '../api/client';

export default function GeoPage() {
  const [geo, setGeo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    analyzeTwin('PT-001')
      .then(({ data }) => setGeo(data.geo_context))
      .catch(() => setError('Unable to fetch geospatial context. Confirm the enrichment service is reachable.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return (
    <div className="loading-container"><div className="loading-spinner" /><div className="loading-text">Fetching geospatial data...</div></div>
  );

  if (error) return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Geospatial Context</h2>
      </div>
      <div className="card" style={{ borderColor: 'var(--accent-red)' }}>
        <div className="card-title" style={{ color: 'var(--accent-red)', marginBottom: 8 }}>Context unavailable</div>
        <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{error}</div>
      </div>
    </div>
  );

  const env = geo?.environment || {};
  const access = geo?.healthcare_access || {};
  const modifiers = geo?.risk_modifiers || {};

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Geospatial Context</h2>
        <p>Environmental risk enrichment using PostGIS + H3 hexagonal indexing + real-time EPA/weather APIs</p>
      </div>

      {/* Location Summary */}
      <div className="grid-4" style={{ marginBottom: 24 }}>
        <div className="metric-card">
          <div className="metric-label">Region</div>
          <div className="metric-value info" style={{ fontSize: 16 }}>{geo?.region?.replace(/_/g, ' ')}</div>
          <div className="metric-change">{geo?.coordinates?.lat?.toFixed(4)}, {geo?.coordinates?.lng?.toFixed(4)}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Air Quality (AQI)</div>
          <div className={`metric-value ${env.aqi > 100 ? 'critical' : env.aqi > 50 ? 'warning' : 'good'}`}>
            {env.aqi}
          </div>
          <div className="metric-change">{env.aqi_category?.replace(/_/g, ' ')}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Heat Index</div>
          <div className={`metric-value ${env.heat_index_f > 90 ? 'warning' : 'good'}`}>
            {env.heat_index_f}°F
          </div>
          <div className="metric-change">Outdoor temperature</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Nearest ER</div>
          <div className={`metric-value ${access.nearest_er_miles > 10 ? 'warning' : 'good'}`}>
            {access.nearest_er_miles} mi
          </div>
          <div className="metric-change">{access.er_status}</div>
        </div>
      </div>

      <div className="grid-2">
        {/* Environment Details */}
        <div className="card">
          <div className="card-header">
            <span className="card-title"><Wind size={14} /> Environmental Factors</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 0', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: 13, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Wind size={14} color="var(--accent-blue)" /> PM2.5 Concentration
              </span>
              <span style={{ fontSize: 13, fontWeight: 600 }}>{env.pm25_ugm3} µg/m³</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 0', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: 13, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Thermometer size={14} color="var(--accent-orange)" /> Heat Index
              </span>
              <span style={{ fontSize: 13, fontWeight: 600 }}>{env.heat_index_f}°F</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 0', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: 13, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Activity size={14} color="var(--accent-green)" /> Pollen Level
              </span>
              <span className={`badge ${env.pollen_level === 'high' || env.pollen_level === 'very_high' ? 'badge-high' : 'badge-low'}`}>
                {env.pollen_level?.replace(/_/g, ' ')}
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 0' }}>
              <span style={{ fontSize: 13, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Building2 size={14} color="var(--accent-purple)" /> ER Capacity
              </span>
              <span style={{ fontSize: 13, fontWeight: 600 }}>{access.er_capacity_pct}%</span>
            </div>
          </div>
        </div>

        {/* Risk Modifiers */}
        <div className="card">
          <div className="card-header">
            <span className="card-title"><Map size={14} /> Location Risk Modifiers</span>
            <span className="badge badge-medium">{Object.keys(modifiers).length} active</span>
          </div>
          {Object.keys(modifiers).length === 0 ? (
            <div style={{ padding: 20, textAlign: 'center', color: 'var(--text-muted)' }}>
              No significant environmental risk modifiers for this patient at current location
            </div>
          ) : (
            Object.entries(modifiers).map(([key, value], i) => (
              <div key={i} className="alert-item">
                <div className={`alert-dot ${value > 1.3 ? 'critical' : 'medium'}`} />
                <div>
                  <div className="alert-message">{key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}</div>
                  <div className="alert-type">Risk multiplier: {value.toFixed(2)}x</div>
                </div>
              </div>
            ))
          )}

          {/* Disease Prevalence */}
          {geo?.disease_prevalence && (
            <div style={{ marginTop: 20 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 8, textTransform: 'uppercase', letterSpacing: 0.5 }}>
                Local Disease Prevalence (per 100k)
              </div>
              {Object.entries(geo.disease_prevalence).map(([disease, rate], i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', fontSize: 13 }}>
                  <span>{disease.toUpperCase()}</span>
                  <span style={{ fontWeight: 600 }}>{rate}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
