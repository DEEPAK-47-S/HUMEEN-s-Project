import React, { useState, useEffect } from 'react';
import { Settings, Key, Shield, Zap, DollarSign, CheckCircle2, AlertTriangle, RefreshCw, Eye, EyeOff } from 'lucide-react';
import { FounderSubNav } from '../../components/layout/FounderSubNav';

interface AIConfigData {
  is_enabled: boolean;
  is_configured: boolean;
  masked_api_key: string | null;
  status: string;
  default_model: string;
  reasoning_model: string;
  realtime_model: string;
  realtime_voice_enabled: boolean;
  daily_budget_usd: number;
  monthly_budget_usd: number;
  available_models: string[];
}

export const AdminAIConfigPage: React.FC = () => {
  const [config, setConfig] = useState<AIConfigData | null>(null);
  const [newApiKey, setNewApiKey] = useState('');
  const [showKey, setShowKey] = useState(false);
  const [isEnabled, setIsEnabled] = useState(false);
  const [defaultModel, setDefaultModel] = useState('gpt-4o');
  const [realtimeEnabled, setRealtimeEnabled] = useState(false);
  const [dailyBudget, setDailyBudget] = useState(10.0);
  const [monthlyBudget, setMonthlyBudget] = useState(100.0);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string; latency?: number } | null>(null);
  const [saveSuccess, setSaveSuccess] = useState(false);

  const fetchConfig = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
      const res = await fetch('http://127.0.0.1:8000/api/v1/ai/admin/config', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data: AIConfigData = await res.json();
        setConfig(data);
        setIsEnabled(data.is_enabled);
        setDefaultModel(data.default_model);
        setRealtimeEnabled(data.realtime_voice_enabled);
        setDailyBudget(data.daily_budget_usd);
        setMonthlyBudget(data.monthly_budget_usd);
      }
    } catch (err) {
      console.error('Failed to fetch AI admin config:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchConfig();
  }, []);

  const handleSave = async () => {
    try {
      setSaving(true);
      setSaveSuccess(false);
      const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
      const payload: any = {
        is_enabled: isEnabled,
        default_model: defaultModel,
        realtime_enabled: realtimeEnabled,
        daily_budget: dailyBudget,
        monthly_budget: monthlyBudget,
      };
      if (newApiKey.trim()) {
        payload.api_key = newApiKey.trim();
      }
      const res = await fetch('http://127.0.0.1:8000/api/v1/ai/admin/config', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });
      if (res.ok) {
        setSaveSuccess(true);
        setNewApiKey('');
        fetchConfig();
        setTimeout(() => setSaveSuccess(false), 4000);
      }
    } catch (err) {
      console.error('Failed to save AI config:', err);
    } finally {
      setSaving(false);
    }
  };

  const handleTestConnection = async () => {
    try {
      setTesting(true);
      setTestResult(null);
      const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
      const res = await fetch('http://127.0.0.1:8000/api/v1/ai/admin/test-connection', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (data.success) {
        setTestResult({
          success: true,
          message: data.message || 'Connected to OpenAI successfully!',
          latency: data.latency_ms,
        });
      } else {
        setTestResult({
          success: false,
          message: data.error || 'Connection failed or API key unconfigured.',
          latency: data.latency_ms,
        });
      }
    } catch (err: any) {
      setTestResult({
        success: false,
        message: err.message || 'Network error probing connection.',
      });
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="space-y-6">
      <FounderSubNav />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <Settings className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Admin AI Configuration & Secret Vault</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Configure OpenAI models, Realtime WebRTC voice, secret key rotation, and strict daily/monthly budgets.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={handleTestConnection}
            disabled={testing}
            className="inline-flex items-center space-x-2 bg-white border border-border hover:bg-gray-50 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-xs"
          >
            <RefreshCw className={`w-4 h-4 ${testing ? 'animate-spin' : ''}`} />
            <span>{testing ? 'Probing...' : 'Test API Probe'}</span>
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
          >
            <span>{saving ? 'Saving...' : 'Save Configuration'}</span>
          </button>
        </div>
      </div>

      {saveSuccess && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-emerald-800 text-sm flex items-center space-x-2">
          <CheckCircle2 className="w-5 h-5 flex-shrink-0" />
          <span>AI configuration and runtime limits updated successfully!</span>
        </div>
      )}

      {testResult && (
        <div
          className={`p-4 border rounded-xl text-sm flex items-start space-x-3 ${
            testResult.success
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-amber-50 border-amber-200 text-amber-800'
          }`}
        >
          {testResult.success ? (
            <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0 mt-0.5" />
          ) : (
            <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
          )}
          <div>
            <div className="font-semibold">
              {testResult.success ? 'Probe Verified' : 'Probe Result / Offline Guard'}
            </div>
            <div className="text-xs mt-0.5">{testResult.message}</div>
            {testResult.latency !== undefined && (
              <div className="text-[11px] font-mono mt-1 opacity-75">
                Latency: {testResult.latency}ms
              </div>
            )}
          </div>
        </div>
      )}

      {/* Main Settings Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* API Key Vault Card */}
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center space-x-2">
            <Key className="w-5 h-5 text-primary" />
            <h3 className="text-base font-bold text-gray-900">OpenAI API Key & Secret Encryption</h3>
          </div>
          <p className="text-xs text-gray-500">
            Stored exclusively in backend memory and encrypted `.env`. Never transmitted to frontend in plaintext.
          </p>

          <div className="space-y-2">
            <label className="text-xs font-semibold text-gray-700">Currently Stored Key</label>
            <div className="p-2.5 bg-gray-50 border border-gray-200 rounded-lg font-mono text-xs text-gray-700 flex items-center justify-between">
              <span>{config?.masked_api_key || 'No key configured (sk-...)'}</span>
              <span
                className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                  config?.is_configured
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-amber-100 text-amber-800'
                }`}
              >
                {config?.is_configured ? 'CONFIGURED' : 'NOT CONFIGURED'}
              </span>
            </div>
          </div>

          <div className="space-y-2 pt-2 border-t border-border">
            <label className="text-xs font-semibold text-gray-700">Rotate / Update API Key</label>
            <div className="relative">
              <input
                type={showKey ? 'text' : 'password'}
                placeholder="Enter new sk-proj-... key to update"
                value={newApiKey}
                onChange={(e) => setNewApiKey(e.target.value)}
                className="w-full pl-3 pr-10 py-2 text-sm border border-border rounded-lg font-mono focus:outline-none focus:ring-2 focus:ring-primary/20"
              />
              <button
                type="button"
                onClick={() => setShowKey(!showKey)}
                className="absolute right-3 top-2.5 text-gray-400 hover:text-gray-600"
              >
                {showKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>
        </div>

        {/* Feature Toggles & Model Selector */}
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center space-x-2">
            <Zap className="w-5 h-5 text-primary" />
            <h3 className="text-base font-bold text-gray-900">Execution Engines & Models</h3>
          </div>

          <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
            <div>
              <div className="text-sm font-semibold text-gray-900">Enable AI Subsystem</div>
              <div className="text-xs text-gray-500">Master feature toggle for agent execution</div>
            </div>
            <input
              type="checkbox"
              checked={isEnabled}
              onChange={(e) => setIsEnabled(e.target.checked)}
              className="w-5 h-5 text-primary rounded focus:ring-primary"
            />
          </div>

          <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
            <div>
              <div className="text-sm font-semibold text-gray-900">Realtime Voice WebRTC</div>
              <div className="text-xs text-gray-500">Allow ephemeral voice sessions in browser</div>
            </div>
            <input
              type="checkbox"
              checked={realtimeEnabled}
              onChange={(e) => setRealtimeEnabled(e.target.checked)}
              className="w-5 h-5 text-primary rounded focus:ring-primary"
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold text-gray-700">Default Intelligence Model</label>
            <select
              value={defaultModel}
              onChange={(e) => setDefaultModel(e.target.value)}
              className="w-full p-2 text-sm border border-border rounded-lg bg-white font-medium focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              {config?.available_models.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              )) || (
                <>
                  <option value="gpt-4o">gpt-4o</option>
                  <option value="gpt-4o-mini">gpt-4o-mini</option>
                  <option value="o1">o1</option>
                  <option value="o3-mini">o3-mini</option>
                </>
              )}
            </select>
          </div>
        </div>

        {/* Budget & Cost Guards */}
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4 md:col-span-2">
          <div className="flex items-center space-x-2">
            <DollarSign className="w-5 h-5 text-emerald-600" />
            <h3 className="text-base font-bold text-gray-900">Financial Guardrails & Spend Caps</h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <label className="text-xs font-semibold text-gray-700">Daily Spend Cap ($ USD)</label>
              <input
                type="number"
                step="1"
                min="1"
                value={dailyBudget}
                onChange={(e) => setDailyBudget(parseFloat(e.target.value) || 0)}
                className="w-full p-2 text-sm border border-border rounded-lg font-mono focus:outline-none focus:ring-2 focus:ring-primary/20"
              />
              <p className="text-[11px] text-gray-500">
                Executions automatically halt if daily OpenAI consumption exceeds this threshold.
              </p>
            </div>
            <div className="space-y-2">
              <label className="text-xs font-semibold text-gray-700">Monthly Spend Cap ($ USD)</label>
              <input
                type="number"
                step="5"
                min="10"
                value={monthlyBudget}
                onChange={(e) => setMonthlyBudget(parseFloat(e.target.value) || 0)}
                className="w-full p-2 text-sm border border-border rounded-lg font-mono focus:outline-none focus:ring-2 focus:ring-primary/20"
              />
              <p className="text-[11px] text-gray-500">
                Monthly hard ceiling. Protects against unexpected high-volume runaway loops.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
