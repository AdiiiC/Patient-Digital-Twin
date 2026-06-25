import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import { Activity, Brain, Shield, Map, GitBranch, Beaker, BarChart3, Heart } from 'lucide-react';
import DashboardPage from './pages/DashboardPage';
import VitalsPage from './pages/VitalsPage';
import RisksPage from './pages/RisksPage';
import GeoPage from './pages/GeoPage';
import FederatedPage from './pages/FederatedPage';
import SimulationPage from './pages/SimulationPage';

export default function App() {
  return (
    <BrowserRouter>
      <div className="app-layout">
        <aside className="sidebar">
          <div className="sidebar-brand">
            <div className="logo">🧬</div>
            <div>
              <h1>Digital Twin</h1>
              <span>Patient Intelligence Platform</span>
            </div>
          </div>

          <div className="nav-section">
            <div className="nav-section-title">Overview</div>
            <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} end>
              <Heart size={18} className="icon" />
              Twin Dashboard
            </NavLink>
            <NavLink to="/vitals" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Activity size={18} className="icon" />
              Vitals Stream
            </NavLink>
          </div>

          <div className="nav-section">
            <div className="nav-section-title">Intelligence</div>
            <NavLink to="/risks" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Shield size={18} className="icon" />
              Risk Analysis
            </NavLink>
            <NavLink to="/geo" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Map size={18} className="icon" />
              Geo Context
            </NavLink>
            <NavLink to="/simulation" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Beaker size={18} className="icon" />
              What-If Simulator
            </NavLink>
          </div>

          <div className="nav-section">
            <div className="nav-section-title">Infrastructure</div>
            <NavLink to="/federated" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <GitBranch size={18} className="icon" />
              Federated Learning
            </NavLink>
          </div>
        </aside>

        <main className="main-content">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/vitals" element={<VitalsPage />} />
            <Route path="/risks" element={<RisksPage />} />
            <Route path="/geo" element={<GeoPage />} />
            <Route path="/simulation" element={<SimulationPage />} />
            <Route path="/federated" element={<FederatedPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
