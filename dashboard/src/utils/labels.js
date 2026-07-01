export const VITAL_LABELS = {
  heart_rate: 'Heart Rate',
  systolic_bp: 'Systolic BP',
  diastolic_bp: 'Diastolic BP',
  spo2: 'SpO\u2082',
  temperature: 'Temperature',
  respiratory_rate: 'Respiratory Rate',
  glucose: 'Glucose',
};

export function prettyVital(key) {
  if (!key) return '';
  return VITAL_LABELS[key] ?? key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

export function titleCase(value) {
  if (!value) return '';
  return value.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

const FACTOR_LABELS = {
  spo2_low: 'SpO\u2082 low',
  systolic_bp_low: 'Systolic BP low',
  heart_rate_elevated: 'Heart rate elevated',
  heart_rate_high: 'Heart rate high',
  respiratory_rate_high: 'Respiratory rate high',
  temperature_high: 'Temperature high',
  age_over_65: 'Age over 65',
  diabetes: 'Diabetes',
  hypertension: 'Hypertension',
};

export function prettyFactor(key) {
  if (!key) return '';
  if (FACTOR_LABELS[key]) return FACTOR_LABELS[key];
  const text = key.replace(/_/g, ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}
