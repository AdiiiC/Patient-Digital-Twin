import axios from 'axios';

const client = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 30000,
});

export const getPatients = () => client.get('/patients');
export const getPatient = (id) => client.get(`/patients/${id}`);
export const createPatient = (patient) => client.post('/patients', patient);
export const getConfig = () => client.get('/config');
export const getConditions = () => client.get('/conditions');
export const analyzeTwin = (patientId) => client.post('/twin/analyze', { patient_id: patientId });
export const getVitals = (patientId, hours = 24) => client.get(`/twin/${patientId}/vitals?hours=${hours}`);
export const getForecast = (patientId) => client.get(`/twin/${patientId}/forecast`);
export const getAlerts = (patientId) => client.get(`/twin/${patientId}/alerts`);
export const getHistory = (patientId) => client.get(`/twin/${patientId}/history`);
export const simulateScenario = (patientId, scenario) =>
  client.post('/twin/simulate', { patient_id: patientId, scenario });
export const getFederatedStatus = () => client.get('/federated/status');
export const triggerFederatedRound = () => client.post('/federated/train-round');

export default client;
