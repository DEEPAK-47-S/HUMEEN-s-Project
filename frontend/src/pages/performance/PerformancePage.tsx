import React, { useState, useEffect } from 'react';
import { 
  Target, 
  Award, 
  TrendingUp, 
  Star, 
  CheckCircle, 
  Calendar,
  AlertCircle
} from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';

interface PerformanceCycle {
  id: string;
  name: string;
  cycle_type: string;
  status: string;
}

interface PerformanceGoal {
  id: string;
  title: string;
  description?: string;
  metric?: string;
  target_value?: number;
  current_value?: number;
  progress_percentage: number;
  status: string;
}

interface EmployeeReview {
  id: string;
  cycle_id: string;
  reviewer_id?: string;
  self_score?: number;
  manager_score?: number;
  final_rating?: string;
  status: string;
}

export const PerformancePage: React.FC = () => {
  const { user } = useAuthStore();
  const [cycles, setCycles] = useState<PerformanceCycle[]>([]);
  const [goals, setGoals] = useState<PerformanceGoal[]>([]);
  const [reviews, setReviews] = useState<EmployeeReview[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [cyclesRes, goalsRes, reviewsRes] = await Promise.all([
        api.get('/performance/cycles').catch(() => ({ data: [] })),
        api.get('/performance/goals').catch(() => ({ data: [] })),
        api.get('/performance/reviews').catch(() => ({ data: [] }))
      ]);
      setCycles(cyclesRes.data);
      setGoals(goalsRes.data);
      setReviews(reviewsRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy">Performance & Appraisals</h1>
          <p className="text-text-muted text-sm mt-1">
            Goal tracking, quarterly reviews, KPI scorecards, and performance evaluation.
          </p>
        </div>
      </div>

      {/* Top Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-border shadow-xs">
          <span className="text-xs font-semibold text-text-muted uppercase">Current Cycle</span>
          <div className="text-xl font-bold text-navy mt-2">
            {cycles[0]?.name || 'Q4 2026 Review Cycle'}
          </div>
          <span className="text-xs text-text-subtle">Status: Active</span>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-border shadow-xs">
          <span className="text-xs font-semibold text-text-muted uppercase">Active Goals</span>
          <div className="text-3xl font-extrabold text-primary mt-2">{goals.length}</div>
          <span className="text-xs text-text-subtle">Assigned quarterly targets</span>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-border shadow-xs">
          <span className="text-xs font-semibold text-text-muted uppercase">Appraisal Status</span>
          <div className="text-3xl font-extrabold text-green-600 mt-2">
            {reviews[0]?.status || 'In Progress'}
          </div>
          <span className="text-xs text-text-subtle">Latest appraisal status</span>
        </div>
      </div>

      {/* Goals & KPIs Tracker */}
      <div className="bg-white rounded-2xl border border-border shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-border flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Target className="w-5 h-5 text-primary" />
            <h2 className="text-base font-semibold text-navy">Quarterly Goals & Milestones</h2>
          </div>
        </div>

        <div className="p-6 divide-y divide-border">
          {loading ? (
            <div className="text-center py-6 text-text-muted">Loading goals...</div>
          ) : goals.length === 0 ? (
            <div className="text-center py-8 text-text-muted">
              No performance goals assigned for this cycle.
            </div>
          ) : (
            goals.map((g) => (
              <div key={g.id} className="py-4 first:pt-0 last:pb-0">
                <div className="flex items-center justify-between mb-2">
                  <div className="font-semibold text-navy">{g.title}</div>
                  <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-blue-50 text-primary">
                    {g.status}
                  </span>
                </div>
                {g.description && <p className="text-xs text-text-muted mb-3">{g.description}</p>}

                <div className="flex items-center justify-between text-xs text-text-muted mb-1">
                  <span>Progress: {g.progress_percentage}%</span>
                  <span>{g.current_value || 0} / {g.target_value || 100} {g.metric || 'units'}</span>
                </div>
                <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                  <div 
                    className="bg-primary h-2 rounded-full transition-all"
                    style={{ width: `${Math.min(100, g.progress_percentage)}%` }}
                  />
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
