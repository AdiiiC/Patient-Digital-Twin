import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import { Activity, Brain, Shield, Map, GitBranch, Beaker, BarChart3, Heart, UserPlus, GitCompareArrows, History } from 'lucide-react';
import DashboardPage from './pages/DashboardPage';
import VitalsPage from './pages/VitalsPage';
import RisksPage from './pages/RisksPage';
import GeoPage from './pages/GeoPage';
import FederatedPage from './pages/FederatedPage';
import SimulationPage from './pages/SimulationPage';
import IntakePage from './pages/IntakePage';
import ComparePage from './pages/ComparePage';
import HistoryPage from './pages/HistoryPage';

export default function App() {
  return (
    <BrowserRouter>
      <div className="app-layout">
        <aside className="sidebar">
          <div className="sidebar-brand">
            <div className="logo"><Activity size={22} /></div>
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
            <NavLink to="/intake" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <UserPlus size={18} className="icon" />
              New Patient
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
            <NavLink to="/compare" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <GitCompareArrows size={18} className="icon" />
              Compare Patients
            </NavLink>
            <NavLink to="/history" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <History size={18} className="icon" />
              Risk Timeline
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
            <Route path="/intake" element={<IntakePage />} />
            <Route path="/risks" element={<RisksPage />} />
            <Route path="/geo" element={<GeoPage />} />
            <Route path="/simulation" element={<SimulationPage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/federated" element={<FederatedPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
