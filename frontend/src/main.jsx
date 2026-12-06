import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import DashboardLayout from './layouts/DashboardLayout';
import PublicLayout from './layouts/PublicLayout';
import AboutPage from './pages/public/AboutPage';
import CategoriesPage from './pages/public/CategoriesPage';
import HowItWorksPage from './pages/public/HowItWorksPage';
import LandingPage from './pages/public/LandingPage';
import LoginPage from './pages/public/LoginPage';
import RegisterPage from './pages/public/RegisterPage';
import OrganizationConsolePage from './pages/organization/OrganizationDashboard';
import OrganizationHistoryPage from './pages/organization/OrganizationHistoryPage';
import OrganizationProfilePage from './pages/organization/OrganizationProfilePage';
import OrganizationRequestDetailPage from './pages/organization/OrganizationRequestDetailPage';
import OrganizationRequestsPage from './pages/organization/OrganizationRequestsPage';
import OrganizationSchedulePage from './pages/organization/OrganizationSchedulePage';
import AdminConsolePage from './pages/admin/AdminConsolePage';
import CreatePickupPage from './pages/user/CreatePickupPage';
import GuidancePage from './pages/user/GuidancePage';
import MyPickupsPage from './pages/user/MyPickupsPage';
import PickupDetailPage from './pages/user/PickupDetailPage';
import RecyclersMapPage from './pages/user/RecyclersMapPage';
import ScannerPage from './pages/user/ScannerPage';
import UserDashboard from './pages/user/UserDashboard';
import UserProfilePage from './pages/user/UserProfilePage';
import './index.css';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<PublicLayout />}>
            <Route path="/" element={<LandingPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/how-it-works" element={<HowItWorksPage />} />
            <Route path="/categories" element={<CategoriesPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
          </Route>

          <Route
            element={
              <ProtectedRoute allowedRoles={['user', 'organization', 'admin']}>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route path="/user" element={<Navigate to="/user/dashboard" replace />} />
            <Route path="/user/dashboard" element={<ProtectedRoute allowedRoles={['user']}><UserDashboard /></ProtectedRoute>} />
            <Route path="/user/scanner" element={<ProtectedRoute allowedRoles={['user']}><ScannerPage /></ProtectedRoute>} />
            <Route path="/user/guidance" element={<ProtectedRoute allowedRoles={['user']}><GuidancePage /></ProtectedRoute>} />
            <Route path="/user/recyclers" element={<ProtectedRoute allowedRoles={['user']}><RecyclersMapPage /></ProtectedRoute>} />
            <Route path="/user/pickups/new" element={<ProtectedRoute allowedRoles={['user']}><CreatePickupPage /></ProtectedRoute>} />
            <Route path="/user/pickups" element={<ProtectedRoute allowedRoles={['user']}><MyPickupsPage /></ProtectedRoute>} />
            <Route path="/user/pickups/:id" element={<ProtectedRoute allowedRoles={['user']}><PickupDetailPage /></ProtectedRoute>} />
            <Route path="/user/profile" element={<ProtectedRoute allowedRoles={['user']}><UserProfilePage /></ProtectedRoute>} />

            <Route path="/organization" element={<Navigate to="/organization/dashboard" replace />} />
            <Route path="/organization/dashboard" element={<ProtectedRoute allowedRoles={['organization']}><OrganizationConsolePage /></ProtectedRoute>} />
            <Route path="/organization/requests" element={<ProtectedRoute allowedRoles={['organization']}><OrganizationRequestsPage /></ProtectedRoute>} />
            <Route path="/organization/requests/:id" element={<ProtectedRoute allowedRoles={['organization']}><OrganizationRequestDetailPage /></ProtectedRoute>} />
            <Route path="/organization/schedule" element={<ProtectedRoute allowedRoles={['organization']}><OrganizationSchedulePage /></ProtectedRoute>} />
            <Route path="/organization/history" element={<ProtectedRoute allowedRoles={['organization']}><OrganizationHistoryPage /></ProtectedRoute>} />
            <Route path="/organization/profile" element={<ProtectedRoute allowedRoles={['organization']}><OrganizationProfilePage /></ProtectedRoute>} />

            <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
            <Route path="/admin/*" element={<ProtectedRoute allowedRoles={['admin']}><AdminConsolePage /></ProtectedRoute>} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
