import React, { Suspense } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import LoadingSpinner from './components/common/LoadingSpinner';
import ErrorBoundary from './components/common/ErrorBoundary';
import ProtectedRoute from './components/common/ProtectedRoute';

// Lazy load pages for better performance
const Login = React.lazy(() => import('./pages/auth/Login'));
const Register = React.lazy(() => import('./pages/auth/Register'));
const Home = React.lazy(() => import('./pages/Home'));
const NotFound = React.lazy(() => import('./pages/NotFound'));

// Player pages
const PlayerDashboard = React.lazy(() => import('./pages/player/Dashboard'));
const PlayerAnalysis = React.lazy(() => import('./pages/player/Analysis'));
const PlayerHistory = React.lazy(() => import('./pages/player/History'));
const PlayerProfile = React.lazy(() => import('./pages/player/Profile'));

// Manager pages
const ManagerDashboard = React.lazy(() => import('./pages/manager/Dashboard'));
const ManagerTeamSelection = React.lazy(() => import('./pages/manager/TeamSelection'));
const ManagerTransfers = React.lazy(() => import('./pages/manager/Transfers'));
const ManagerAnalytics = React.lazy(() => import('./pages/manager/Analytics'));

// Admin pages
const AdminMLModels = React.lazy(() => import('./pages/admin/MLModels'));
const AdminUsers = React.lazy(() => import('./pages/admin/Users'));
const AdminSystem = React.lazy(() => import('./pages/admin/System'));

function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider>
        <AuthProvider>
          <Router>
            <Suspense fallback={<LoadingSpinner fullScreen />}>
              <Routes>
                {/* Public Routes */}
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
                <Route path="/" element={<Home />} />
                
                {/* Player Routes */}
                <Route
                  path="/player/dashboard"
                  element={
                    <ProtectedRoute role="player">
                      <PlayerDashboard />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/player/analysis"
                  element={
                    <ProtectedRoute role="player">
                      <PlayerAnalysis />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/player/history"
                  element={
                    <ProtectedRoute role="player">
                      <PlayerHistory />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/player/profile"
                  element={
                    <ProtectedRoute role="player">
                      <PlayerProfile />
                    </ProtectedRoute>
                  }
                />
                
                {/* Manager Routes */}
                <Route
                  path="/manager/dashboard"
                  element={
                    <ProtectedRoute role="manager">
                      <ManagerDashboard />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/manager/team-selection"
                  element={
                    <ProtectedRoute role="manager">
                      <ManagerTeamSelection />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/manager/transfers"
                  element={
                    <ProtectedRoute role="manager">
                      <ManagerTransfers />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/manager/analytics"
                  element={
                    <ProtectedRoute role="manager">
                      <ManagerAnalytics />
                    </ProtectedRoute>
                  }
                />
                
                {/* Admin Routes */}
                <Route
                  path="/admin/models"
                  element={
                    <ProtectedRoute role="admin">
                      <AdminMLModels />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/admin/users"
                  element={
                    <ProtectedRoute role="admin">
                      <AdminUsers />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/admin/system"
                  element={
                    <ProtectedRoute role="admin">
                      <AdminSystem />
                    </ProtectedRoute>
                  }
                />
                
                {/* 404 Route */}
                <Route path="/404" element={<NotFound />} />
                <Route path="*" element={<Navigate to="/404" replace />} />
              </Routes>
            </Suspense>
          </Router>
        </AuthProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}

export default App;