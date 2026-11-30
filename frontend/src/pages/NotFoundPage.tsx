import React from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, Home, ArrowLeft } from 'lucide-react';

export const NotFoundPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center text-center p-6 space-y-4">
      <div className="w-16 h-16 rounded-2xl bg-rose-50 text-rose-600 flex items-center justify-center border border-rose-100 shadow-xs">
        <AlertCircle className="w-8 h-8" />
      </div>
      <div className="space-y-1">
        <h1 className="text-2xl font-bold text-gray-900 tracking-tight">404 - Page Not Found</h1>
        <p className="text-sm text-text-muted max-w-md">
          The requested page route does not exist in HUMEEN OS or has been moved to a canonical workspace.
        </p>
      </div>
      <div className="flex items-center space-x-3 pt-2">
        <button
          onClick={() => navigate(-1)}
          className="inline-flex items-center space-x-1.5 px-4 py-2 border border-border bg-white hover:bg-surface-secondary text-xs font-semibold text-text-main rounded-lg transition-colors shadow-2xs"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Go Back</span>
        </button>
        <button
          onClick={() => navigate('/')}
          className="inline-flex items-center space-x-1.5 px-4 py-2 bg-primary hover:bg-primary-hover text-white text-xs font-semibold rounded-lg transition-colors shadow-xs"
        >
          <Home className="w-4 h-4" />
          <span>Executive Dashboard</span>
        </button>
      </div>
    </div>
  );
};
