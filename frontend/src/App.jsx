import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { ToastProvider } from './components/common/Toast';
import ProtectedRoute from './components/common/ProtectedRoute';
import DashboardLayout from './components/layout/DashboardLayout';

// Pages
import Login from './pages/Login';
import Register from './pages/Register';
import ForgotPassword from './pages/ForgotPassword';
import ResetPassword from './pages/ResetPassword';
import Dashboard from './pages/Dashboard';
import Papers from './pages/Papers';
import PromptsFramework from './pages/PromptsFramework';
import ResearchChat from './pages/ResearchChat';
import PaperComparison from './pages/PaperComparison';
import LiteratureReview from './pages/LiteratureReview';
import ResearchGaps from './pages/ResearchGaps';
import ExportCenter from './pages/ExportCenter';
import BenchmarkDashboard from './pages/BenchmarkDashboard';
import ResearchResults from './pages/ResearchResults';
import Profile from './pages/Profile';

function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <Router>
            <Routes>
              {/* Public Auth Routes */}
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/reset-password" element={<ResetPassword />} />

              {/* Protected Routes inside Dashboard Layout */}
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Dashboard />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/papers"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Papers />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/prompts"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <PromptsFramework />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/chat"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ResearchChat />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/compare"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <PaperComparison />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/review"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <LiteratureReview />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/gaps"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ResearchGaps />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/export"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ExportCenter />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/benchmarks"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <BenchmarkDashboard />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/research-results"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ResearchResults />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Profile />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />

              {/* Default redirects */}
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </Router>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}

export default App;
