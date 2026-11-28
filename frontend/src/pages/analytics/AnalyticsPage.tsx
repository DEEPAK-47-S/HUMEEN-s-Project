import React, { useState } from 'react';
import { BarChart3, TrendingUp, DollarSign, Users, Award, MapPin, ArrowUpRight } from 'lucide-react';

export const AnalyticsPage: React.FC = () => {
  const [timeframe, setTimeframe] = useState('Q4 2026');

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <BarChart3 className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Executive Business Intelligence & BI</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Multi-branch financial consolidation, team productivity, deal flow, and AI agent automation metrics.
          </p>
        </div>
        <select
          value={timeframe}
          onChange={(e) => setTimeframe(e.target.value)}
          className="text-sm border border-border rounded-lg px-3 py-2 bg-white text-gray-700 font-medium focus:outline-none focus:ring-2 focus:ring-primary/20"
        >
          <option>Q4 2026 (Oct - Dec)</option>
          <option>Q3 2026 (Jul - Sep)</option>
          <option>Full Fiscal Year 2026-27</option>
        </select>
      </div>

      {/* Top Level Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Gross Revenue</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">₹1.48 Crores</div>
          <div className="flex items-center space-x-1 text-xs text-emerald-600 font-medium mt-1">
            <TrendingUp className="w-3.5 h-3.5" />
            <span>+28.4% QoQ</span>
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Operating Margin</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">42.8%</div>
          <div className="text-xs text-text-muted mt-1">After payroll & cloud infra</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">AI Workflows Run</div>
          <div className="text-2xl font-bold text-primary mt-2">1,840 Tasks</div>
          <div className="text-xs text-emerald-600 font-medium mt-1">99.2% autonomous success</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Client Retention</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">97.5%</div>
          <div className="text-xs text-emerald-600 font-medium mt-1">Top-tier enterprise tier</div>
        </div>
      </div>

      {/* Chennai vs Coimbatore Hub Comparison */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <MapPin className="w-5 h-5 text-primary" />
              <h3 className="text-lg font-bold text-gray-900">Chennai HQ Performance</h3>
            </div>
            <span className="text-xs font-semibold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full">
              Primary Hub
            </span>
          </div>
          <div className="space-y-3 pt-2">
            <div>
              <div className="flex justify-between text-xs font-medium text-gray-600 mb-1">
                <span>Revenue Contribution</span>
                <span className="font-bold text-gray-900">₹98.5 Lakhs (66.5%)</span>
              </div>
              <div className="w-full bg-gray-100 rounded-full h-2">
                <div className="bg-primary h-2 rounded-full" style={{ width: '66.5%' }}></div>
              </div>
            </div>
            <div>
              <div className="flex justify-between text-xs font-medium text-gray-600 mb-1">
                <span>Productivity Index</span>
                <span className="font-bold text-gray-900">94.2 / 100</span>
              </div>
              <div className="w-full bg-gray-100 rounded-full h-2">
                <div className="bg-emerald-500 h-2 rounded-full" style={{ width: '94.2%' }}></div>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3 pt-2 text-xs">
              <div className="bg-gray-50 p-3 rounded-lg">
                <div className="text-gray-500">Active Deals</div>
                <div className="text-base font-bold text-gray-900">18 Enterprise</div>
              </div>
              <div className="bg-gray-50 p-3 rounded-lg">
                <div className="text-gray-500">Engineers</div>
                <div className="text-base font-bold text-gray-900">38 Headcount</div>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <MapPin className="w-5 h-5 text-indigo-600" />
              <h3 className="text-lg font-bold text-gray-900">Coimbatore Hub Performance</h3>
            </div>
            <span className="text-xs font-semibold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-full">
              Regional Growth Hub
            </span>
          </div>
          <div className="space-y-3 pt-2">
            <div>
              <div className="flex justify-between text-xs font-medium text-gray-600 mb-1">
                <span>Revenue Contribution</span>
                <span className="font-bold text-gray-900">₹49.5 Lakhs (33.5%)</span>
              </div>
              <div className="w-full bg-gray-100 rounded-full h-2">
                <div className="bg-indigo-600 h-2 rounded-full" style={{ width: '33.5%' }}></div>
              </div>
            </div>
            <div>
              <div className="flex justify-between text-xs font-medium text-gray-600 mb-1">
                <span>Productivity Index</span>
                <span className="font-bold text-gray-900">91.8 / 100</span>
              </div>
              <div className="w-full bg-gray-100 rounded-full h-2">
                <div className="bg-emerald-500 h-2 rounded-full" style={{ width: '91.8%' }}></div>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3 pt-2 text-xs">
              <div className="bg-gray-50 p-3 rounded-lg">
                <div className="text-gray-500">Active Deals</div>
                <div className="text-base font-bold text-gray-900">12 Regional</div>
              </div>
              <div className="bg-gray-50 p-3 rounded-lg">
                <div className="text-gray-500">Engineers & Sales</div>
                <div className="text-base font-bold text-gray-900">24 Headcount</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
