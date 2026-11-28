import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '../../stores/authStore';

interface FounderGuardProps {
  children: React.ReactNode;
}

export const FounderGuard: React.FC<FounderGuardProps> = ({ children }) => {
  const { user, token } = useAuthStore();
  const location = useLocation();

  if (!token) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  const isFounder = user?.roles?.some((role) =>
    ['Founder', 'Super Admin'].includes(role)
  );

  if (!isFounder) {
    // Clean redirect to main dashboard if unauthorized
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
};

export default FounderGuard;
