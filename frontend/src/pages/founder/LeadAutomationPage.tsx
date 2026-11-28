import React, { useState, useEffect } from 'react';
import { Megaphone, Globe, PhoneCall, Sparkles, CheckCircle2, AlertTriangle, ShieldCheck, RefreshCw, Send } from 'lucide-react';
import { FounderSubNav } from '../../components/layout/FounderSubNav';

interface Lead {
  id: string;
  business_name: string;
  city: string;
  industry: string;
  contact_person: string;
  phone: string;
  website: string;
  audit_score: number;
  audit_issues: string[];
  recommended_offering: string;
  status: string;
  dnd_registered: boolean;
}

export const LeadAutomationPage: React.FC = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [language, setLanguage] = useState<'Tamil' | 'English' | 'Bilingual'>('Bilingual');
  const [generatedScript, setGeneratedScript] = useState<string>('');
  const [talkingPoints, setTalkingPoints] = useState<string[]>([]);
  const [loadingLeads, setLoadingLeads] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [previewingCall, setPreviewingCall] = useState(false);
  const [callCompliance, setCallCompliance] = useState<any>(null);

  const fetchLeads = async () => {
    try {
      setLoadingLeads(true);
      const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
      const res = await fetch('http://127.0.0.1:8000/api/v1/ai/lead-automation/leads', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setLeads(data.leads || []);
        if (data.leads?.length > 0) {
          setSelectedLead(data.leads[0]);
        }
      }
    } catch (err) {
      console.error('Failed to load leads:', err);
    } finally {
      setLoadingLeads(false);
    }
  };

  useEffect(() => {
    fetchLeads();
  }, []);

  const handleGenerateScript = async () => {
    if (!selectedLead) return;
    try {
      setGenerating(true);
      const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
      const res = await fetch('http://127.0.0.1:8000/api/v1/ai/lead-automation/generate-script', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          lead_name: selectedLead.contact_person,
          company_name: selectedLead.business_name,
          industry: selectedLead.industry,
          website_status: selectedLead.audit_issues.join(', '),
          language: language,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setGeneratedScript(data.script);
        setTalkingPoints(data.key_talking_points || []);
      }
    } catch (err) {
      console.error('Failed to generate script:', err);
    } finally {
      setGenerating(false);
    }
  };

  const handlePreviewCall = async () => {
    if (!selectedLead) return;
    try {
      setPreviewingCall(true);
      const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
      const res = await fetch('http://127.0.0.1:8000/api/v1/ai/lead-automation/call-preview', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          lead_id: selectedLead.id,
          phone_number: selectedLead.phone,
          lead_name: selectedLead.contact_person,
          company_name: selectedLead.business_name,
          call_hour_ist: new Date().getHours(),
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setCallCompliance(data);
      }
    } catch (err) {
      console.error('Failed to check call compliance:', err);
    } finally {
      setPreviewingCall(false);
    }
  };

  return (
    <div className="space-y-6">
      <FounderSubNav />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <Megaphone className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Automated Lead Discovery & Voice Outreach</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Automated website audits, AI qualification scripts (Tamil/English), and TRAI-compliant outreach.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Discovered Leads List */}
        <div className="bg-white border border-border rounded-xl p-5 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-gray-900">Discovered Business Prospects</h3>
            <span className="text-xs text-primary font-semibold">{leads.length} Available</span>
          </div>

          <div className="space-y-2 max-h-[500px] overflow-y-auto">
            {leads.map((l) => (
              <div
                key={l.id}
                onClick={() => {
                  setSelectedLead(l);
                  setGeneratedScript('');
                  setCallCompliance(null);
                }}
                className={`p-3.5 rounded-lg border cursor-pointer transition-colors ${
                  selectedLead?.id === l.id
                    ? 'border-primary bg-primary-light/30'
                    : 'border-border hover:bg-gray-50'
                }`}
              >
                <div className="flex items-start justify-between">
                  <div className="font-semibold text-sm text-gray-900">{l.business_name}</div>
                  <span
                    className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                      l.audit_score < 30
                        ? 'bg-rose-100 text-rose-700'
                        : l.audit_score < 60
                        ? 'bg-amber-100 text-amber-700'
                        : 'bg-emerald-100 text-emerald-700'
                    }`}
                  >
                    Audit: {l.audit_score}/100
                  </span>
                </div>
                <div className="text-xs text-gray-500 mt-1">
                  {l.contact_person} • {l.city}
                </div>
                <div className="text-[11px] text-primary font-medium mt-1.5 truncate">
                  Target: {l.recommended_offering}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Center/Right: Lead Details & Script Generator */}
        <div className="lg:col-span-2 space-y-6">
          {selectedLead && (
            <div className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-lg font-bold text-gray-900">{selectedLead.business_name}</h3>
                  <div className="text-xs text-gray-500 mt-0.5">
                    {selectedLead.contact_person} ({selectedLead.phone}) • {selectedLead.industry}
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-xs text-gray-400">Website Status</div>
                  <div className="text-xs font-mono font-medium text-gray-700">{selectedLead.website}</div>
                </div>
              </div>

              {/* Audit Findings Badge */}
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-3 space-y-1.5">
                <div className="text-xs font-semibold text-gray-700">Audit Diagnosis:</div>
                <div className="flex flex-wrap gap-1.5">
                  {selectedLead.audit_issues.map((iss, i) => (
                    <span key={i} className="px-2 py-0.5 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-md">
                      {iss}
                    </span>
                  ))}
                </div>
              </div>

              {/* Generator Controls */}
              <div className="flex items-center justify-between pt-2 border-t border-border">
                <div className="flex items-center space-x-2">
                  <span className="text-xs font-semibold text-gray-700">Language:</span>
                  {(['Bilingual', 'Tamil', 'English'] as const).map((lang) => (
                    <button
                      key={lang}
                      onClick={() => setLanguage(lang)}
                      className={`px-2.5 py-1 text-xs font-medium rounded-lg transition-colors ${
                        language === lang
                          ? 'bg-primary text-white'
                          : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                      }`}
                    >
                      {lang}
                    </button>
                  ))}
                </div>
                <div className="flex items-center space-x-2">
                  <button
                    onClick={handlePreviewCall}
                    disabled={previewingCall}
                    className="inline-flex items-center space-x-1.5 bg-white border border-border hover:bg-gray-50 text-gray-700 px-3 py-1.5 rounded-lg text-xs font-semibold shadow-xs"
                  >
                    <PhoneCall className="w-3.5 h-3.5 text-primary" />
                    <span>Check Calling Window & DND</span>
                  </button>
                  <button
                    onClick={handleGenerateScript}
                    disabled={generating}
                    className="inline-flex items-center space-x-1.5 bg-primary hover:bg-primary-hover text-white px-3 py-1.5 rounded-lg text-xs font-semibold shadow-xs"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    <span>{generating ? 'Composing...' : 'Generate AI Script'}</span>
                  </button>
                </div>
              </div>

              {/* Compliance Status Modal/Banner */}
              {callCompliance && (
                <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg text-xs space-y-1">
                  <div className="font-semibold text-blue-900 flex items-center space-x-1">
                    <ShieldCheck className="w-4 h-4 text-blue-700" />
                    <span>TRAI Compliance & DND Check Result</span>
                  </div>
                  <div className="text-blue-800">
                    Window: <strong>{callCompliance.compliance.calling_window_ist}</strong> (Status: {callCompliance.compliance.within_trai_calling_hours ? 'VERIFIED' : 'OUTSIDE HOURS'})
                  </div>
                  <div className="text-blue-800">
                    National DND Registry: {callCompliance.compliance.dnd_registry_clear ? 'CLEAR (Eligible)' : 'BLOCKED'}
                  </div>
                  <div className="text-blue-800 font-semibold">
                    Simulation: {callCompliance.simulation_status}
                  </div>
                </div>
              )}

              {/* Script Box */}
              {generatedScript && (
                <div className="space-y-3 pt-2">
                  <label className="text-xs font-bold text-gray-900">Personalized Outreach Script</label>
                  <div className="p-4 bg-gray-50 border border-gray-200 rounded-lg text-sm text-gray-800 leading-relaxed font-sans">
                    {generatedScript}
                  </div>
                  {talkingPoints.length > 0 && (
                    <div className="space-y-1">
                      <div className="text-xs font-semibold text-gray-700">Key Conversation Objectives:</div>
                      <ul className="list-disc pl-5 text-xs text-gray-600 space-y-0.5">
                        {talkingPoints.map((tp, idx) => (
                          <li key={idx}>{tp}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
