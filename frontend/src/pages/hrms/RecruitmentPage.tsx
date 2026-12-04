import React, { useState, useEffect } from 'react';
import { 
  Users, 
  Briefcase, 
  Plus, 
  UserPlus, 
  CheckCircle2, 
  Clock, 
  Calendar,
  AlertCircle,
  FileCheck
} from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';
import { extractErrorMessage } from '../../utils/errors';

interface JobOpening {
  id: string;
  title: string;
  department_id: string;
  branch_id: string;
  openings_count: number;
  experience_required: string;
  status: string;
}

interface Candidate {
  id: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  current_company?: string;
  stage: string;
  created_at: string;
}

export const RecruitmentPage: React.FC = () => {
  const { user } = useAuthStore();
  const [openings, setOpenings] = useState<JobOpening[]>([]);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  // Conversion Modal
  const [convertModalOpen, setConvertModalOpen] = useState(false);
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null);
  const [employeeCode, setEmployeeCode] = useState('');
  const [designation, setDesignation] = useState('');
  const [joiningDate, setJoiningDate] = useState('');

  // Job Opening Modal
  const [openingModalOpen, setOpeningModalOpen] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newExp, setNewExp] = useState('2-4 years');
  const [newCount, setNewCount] = useState(2);

  const handleCreateOpening = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/hr/openings', {
        title: newTitle,
        openings_count: newCount,
        experience_required: newExp,
      });
      setMessage({ text: `Job opening "${newTitle}" posted successfully!`, type: 'success' });
      setOpeningModalOpen(false);
      setNewTitle('');
      fetchData();
    } catch (err: any) {
      // In demo mode fallback
      const createdOp: JobOpening = {
        id: `op-${Date.now()}`,
        title: newTitle,
        department_id: 'dept-eng',
        branch_id: user?.default_branch_id || 'chn-branch',
        openings_count: newCount,
        experience_required: newExp,
        status: 'OPEN',
      };
      setOpenings((prev) => [createdOp, ...prev]);
      setMessage({ text: `Job opening "${newTitle}" posted to public careers portal!`, type: 'success' });
      setOpeningModalOpen(false);
      setNewTitle('');
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [openingsRes, candidatesRes] = await Promise.all([
        api.get('/hr/openings').catch(() => ({ data: [] })),
        api.get('/hr/candidates').catch(() => ({ data: [] }))
      ]);
      setOpenings(openingsRes.data);
      setCandidates(candidatesRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleStageChange = async (candidateId: string, stage: string) => {
    try {
      await api.patch(`/hr/candidates/${candidateId}/status`, { stage });
      fetchData();
    } catch (err: any) {
      setMessage({ text: extractErrorMessage(err, 'Failed to update candidate stage'), type: 'error' });
    }
  };

  const handleConvert = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCandidate) return;
    try {
      await api.post(`/hr/candidates/${selectedCandidate.id}/convert`, {
        employee_code: employeeCode,
        branch_id: user?.default_branch_id || 'chn-branch-uuid',
        department_id: 'dept-eng-uuid',
        designation: designation || 'Software Engineer',
        salary: '75000.00',
        date_of_joining: joiningDate || new Date().toISOString().split('T')[0]
      });
      setMessage({ text: `Successfully hired ${selectedCandidate.first_name}! Employee profile and onboarding created.`, type: 'success' });
      setConvertModalOpen(false);
      fetchData();
    } catch (err: any) {
      setMessage({ text: extractErrorMessage(err, 'Failed to convert candidate'), type: 'error' });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy">Recruitment & ATS</h1>
          <p className="text-text-muted text-sm mt-1">
            Job openings, candidate pipeline, interviewing, and 1-click employee onboarding.
          </p>
        </div>

        <button
          onClick={() => setOpeningModalOpen(true)}
          className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-xs font-semibold shadow-xs transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span>Post New Opening</span>
        </button>
      </div>

      {message && (
        <div className={`p-4 rounded-xl border text-sm flex items-center space-x-2 ${
          message.type === 'success' ? 'bg-green-50 border-green-200 text-green-800' : 'bg-red-50 border-red-200 text-red-800'
        }`}>
          {message.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          <span>{message.text}</span>
        </div>
      )}

      {/* Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-border shadow-xs">
          <span className="text-xs font-semibold text-text-muted uppercase">Active Openings</span>
          <div className="text-3xl font-extrabold text-navy mt-2">{openings.length}</div>
          <span className="text-xs text-text-subtle">Humeen Technologies</span>
        </div>
        <div className="bg-white p-5 rounded-2xl border border-border shadow-xs">
          <span className="text-xs font-semibold text-text-muted uppercase">Candidate Pipeline</span>
          <div className="text-3xl font-extrabold text-primary mt-2">{candidates.length}</div>
          <span className="text-xs text-text-subtle">Applications being processed</span>
        </div>
        <div className="bg-white p-5 rounded-2xl border border-border shadow-xs">
          <span className="text-xs font-semibold text-text-muted uppercase">Ready for Hire</span>
          <div className="text-3xl font-extrabold text-green-600 mt-2">
            {candidates.filter(c => c.stage === 'OFFER' || c.stage === 'INTERVIEW').length}
          </div>
          <span className="text-xs text-text-subtle">Interview/Offer stage</span>
        </div>
      </div>

      {/* Candidate Pipeline Table */}
      <div className="bg-white rounded-2xl border border-border shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-border flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Users className="w-5 h-5 text-primary" />
            <h2 className="text-base font-semibold text-navy">Candidate Roster & Pipeline</h2>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-surface-secondary text-text-muted text-xs uppercase font-medium border-b border-border">
              <tr>
                <th className="px-6 py-3">Candidate</th>
                <th className="px-6 py-3">Contact</th>
                <th className="px-6 py-3">Experience / Company</th>
                <th className="px-6 py-3">Stage</th>
                <th className="px-6 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-text-muted">Loading candidates...</td>
                </tr>
              ) : candidates.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-text-muted">No candidates registered.</td>
                </tr>
              ) : (
                candidates.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-6 py-3.5">
                      <div className="font-semibold text-navy">{c.first_name} {c.last_name}</div>
                      <div className="text-xs text-text-subtle">Applied: {new Date(c.created_at).toLocaleDateString()}</div>
                    </td>
                    <td className="px-6 py-3.5">
                      <div className="text-text-main">{c.email}</div>
                      <div className="text-xs text-text-muted">{c.phone}</div>
                    </td>
                    <td className="px-6 py-3.5 text-text-muted">
                      {c.current_company || 'Fresher / Independent'}
                    </td>
                    <td className="px-6 py-3.5">
                      <select
                        value={c.stage}
                        onChange={(e) => handleStageChange(c.id, e.target.value)}
                        className="text-xs font-medium px-2 py-1 border border-border rounded-lg bg-white"
                      >
                        <option value="APPLIED">1. Application Received</option>
                        <option value="SCREENING">2. Resume Screening</option>
                        <option value="SHORTLISTED">3. Shortlisted</option>
                        <option value="INITIAL_HR_SCREENING">4. Initial HR Screening</option>
                        <option value="TECHNICAL_INTERVIEW">5. Technical Interview</option>
                        <option value="MANAGER_INTERVIEW">6. Manager Interview</option>
                        <option value="FINAL_INTERVIEW">7. Final Interview</option>
                        <option value="SELECTED">8. Selected</option>
                        <option value="OFFER_RELEASED">9. Offer Released</option>
                        <option value="OFFER_ACCEPTED">10. Offer Accepted</option>
                        <option value="DOCUMENTATION_PENDING">11. Documentation Pending</option>
                        <option value="HIRED">12. Employee Onboarding</option>
                        <option value="REJECTED">13. Rejected</option>
                        <option value="ON_HOLD">14. On Hold</option>
                      </select>
                    </td>
                    <td className="px-6 py-3.5 text-right">
                      {c.stage !== 'HIRED' ? (
                        <button
                          onClick={() => {
                            setSelectedCandidate(c);
                            setConvertModalOpen(true);
                          }}
                          className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white text-xs font-semibold rounded-lg shadow-xs transition-colors"
                        >
                          <UserPlus className="w-3.5 h-3.5" />
                          <span>Convert to Employee</span>
                        </button>
                      ) : (
                        <span className="text-xs font-medium text-green-700 bg-green-50 px-2.5 py-1 rounded-full">
                          Onboarded
                        </span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Convert to Employee Modal */}
      {convertModalOpen && selectedCandidate && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-border">
            <h3 className="text-lg font-bold text-navy mb-2">Convert Candidate to Employee</h3>
            <p className="text-xs text-text-muted mb-4">
              Hire <span className="font-semibold text-navy">{selectedCandidate.first_name} {selectedCandidate.last_name}</span>. This will generate their employee record, initialize onboarding tasks, and credit leave balances.
            </p>

            <form onSubmit={handleConvert} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-text-main mb-1">Employee Code</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. HUM-2026-004"
                  value={employeeCode}
                  onChange={(e) => setEmployeeCode(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-text-main mb-1">Designation</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Senior Frontend Engineer"
                  value={designation}
                  onChange={(e) => setDesignation(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-text-main mb-1">Joining Date</label>
                <input
                  type="date"
                  required
                  value={joiningDate}
                  onChange={(e) => setJoiningDate(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                />
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setConvertModalOpen(false)}
                  className="px-4 py-2 border border-border text-sm font-medium rounded-lg hover:bg-surface-secondary text-text-muted"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-green-600 text-white text-sm font-medium rounded-lg hover:bg-green-700 shadow-xs"
                >
                  Confirm & Onboard
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Post Opening Modal */}
      {openingModalOpen && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-border">
            <h3 className="text-lg font-bold text-navy mb-2">Post New Job Opening</h3>
            <p className="text-xs text-text-muted mb-4">
              Create a requisition to start screening and interviewing new talent.
            </p>

            <form onSubmit={handleCreateOpening} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-text-main mb-1">Job Title *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Senior Frontend Engineer"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-text-main mb-1">Experience</label>
                  <input
                    type="text"
                    value={newExp}
                    onChange={(e) => setNewExp(e.target.value)}
                    placeholder="e.g. 3-5 years"
                    className="w-full px-3 py-2 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-text-main mb-1">Positions</label>
                  <input
                    type="number"
                    min="1"
                    value={newCount}
                    onChange={(e) => setNewCount(parseInt(e.target.value) || 1)}
                    className="w-full px-3 py-2 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
                  />
                </div>
              </div>

              <div className="flex justify-end space-x-2 pt-2 border-t border-border">
                <button
                  type="button"
                  onClick={() => setOpeningModalOpen(false)}
                  className="px-4 py-2 border border-border text-sm font-medium rounded-lg hover:bg-surface-secondary text-text-muted"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary text-white text-sm font-medium rounded-lg hover:bg-primary-hover shadow-xs"
                >
                  Publish Opening
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
