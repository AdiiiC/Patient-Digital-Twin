import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { UserPlus } from 'lucide-react';
import { createPatient, getConditions } from '../api/client';

const EMPTY = {
  name: '',
  age: '',
  sex: 'Female',
  conditions: '',
  medications: '',
  allergies: '',
  genomic_variants: '',
  location_lat: '40.7128',
  location_lng: '-74.0060',
};

function parseList(value) {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}

function parseVariants(value) {
  const variants = {};
  for (const pair of parseList(value)) {
    const [gene, genotype] = pair.split(':').map((part) => part?.trim());
    if (gene && genotype) variants[gene] = genotype;
  }
  return variants;
}

export default function IntakePage() {
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [catalog, setCatalog] = useState([]);

  useEffect(() => {
    getConditions()
      .then(({ data }) => setCatalog(data.conditions || []))
      .catch(() => setCatalog([]));
  }, []);

  const update = (key) => (event) => setForm((prev) => ({ ...prev, [key]: event.target.value }));

  const ageValue = Number(form.age);
  const ageValid = form.age !== '' && Number.isFinite(ageValue) && ageValue >= 0 && ageValue <= 120;
  const nameValid = form.name.trim().length > 0;
  const canSubmit = nameValid && ageValid && !submitting;

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!canSubmit) return;
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        name: form.name.trim(),
        age: ageValue,
        sex: form.sex,
        conditions: parseList(form.conditions),
        medications: parseList(form.medications),
        allergies: parseList(form.allergies),
        genomic_variants: parseVariants(form.genomic_variants),
        location_lat: Number(form.location_lat) || 40.7128,
        location_lng: Number(form.location_lng) || -74.006,
      };
      const { data } = await createPatient(payload);
      navigate(`/?patient=${data.patient_id}`);
    } catch (err) {
      setError('Unable to register the patient. Confirm the intake service is reachable.');
      setSubmitting(false);
    }
  };

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>New Patient Intake</h2>
        <p>Capture a patient profile and run the full digital twin pipeline against it</p>
      </div>

      {error && (
        <div className="card" style={{ borderColor: 'var(--accent-red)', marginBottom: 20 }}>
          <div className="card-title" style={{ color: 'var(--accent-red)', marginBottom: 8 }}>Intake failed</div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{error}</div>
        </div>
      )}

      <div className="card">
        <form className="intake-form" onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="name">Full Name</label>
            <input id="name" value={form.name} onChange={update('name')} placeholder="e.g. Eleanor Vance" />
            {!nameValid && form.name.length > 0 && <span className="error-text">Name is required.</span>}
          </div>

          <div className="field">
            <label htmlFor="age">Age</label>
            <input id="age" type="number" min="0" max="120" value={form.age} onChange={update('age')} placeholder="0 – 120" />
            {!ageValid && form.age !== '' && <span className="error-text">Enter an age between 0 and 120.</span>}
          </div>

          <div className="field">
            <label htmlFor="sex">Sex</label>
            <select id="sex" value={form.sex} onChange={update('sex')}>
              <option value="Female">Female</option>
              <option value="Male">Male</option>
              <option value="Other">Other</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="conditions">Conditions</label>
            <input id="conditions" list="conditions-catalog" value={form.conditions} onChange={update('conditions')} placeholder="hypertension, afib, T2DM" />
            <datalist id="conditions-catalog">
              {catalog.map((c) => (
                <option key={c.canonical} value={c.display}>{`${c.system} · ICD-10 ${c.icd10}`}</option>
              ))}
            </datalist>
            <span className="hint">Any known condition works — names autocomplete; final mapping shows after analysis</span>
          </div>

          <div className="field">
            <label htmlFor="medications">Medications</label>
            <input id="medications" value={form.medications} onChange={update('medications')} placeholder="metformin, lisinopril" />
            <span className="hint">Comma separated</span>
          </div>

          <div className="field">
            <label htmlFor="allergies">Allergies</label>
            <input id="allergies" value={form.allergies} onChange={update('allergies')} placeholder="penicillin, sulfa" />
            <span className="hint">Comma separated</span>
          </div>

          <div className="field full">
            <label htmlFor="variants">Genomic Variants</label>
            <input id="variants" value={form.genomic_variants} onChange={update('genomic_variants')} placeholder="CYP2D6:*1/*1, VKORC1:A/A" />
            <span className="hint">gene:genotype pairs, comma separated</span>
          </div>

          <div className="field">
            <label htmlFor="lat">Latitude</label>
            <input id="lat" type="number" step="any" value={form.location_lat} onChange={update('location_lat')} />
          </div>

          <div className="field">
            <label htmlFor="lng">Longitude</label>
            <input id="lng" type="number" step="any" value={form.location_lng} onChange={update('location_lng')} />
          </div>

          <div className="field full">
            <button type="submit" className="btn btn-primary" disabled={!canSubmit}>
              <UserPlus size={16} />
              {submitting ? 'Registering and analyzing...' : 'Create and analyze twin'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
