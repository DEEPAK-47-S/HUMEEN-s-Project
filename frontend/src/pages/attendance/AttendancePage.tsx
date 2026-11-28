import React, { useState, useEffect } from 'react';
import { 
  Clock, 
  MapPin, 
  CheckCircle, 
  AlertCircle, 
  Calendar, 
  ArrowRight, 
  FileEdit,
  History
} from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';
import { extractErrorMessage } from '../../utils/errors';

interface AttendanceRecord {
  id: string;
  work_date: string;
  clock_in: string | null;
  clock_out: string | null;
  total_hours: number;
  is_late: boolean;
  late_minutes: number;
  status: string;
  clock_in_location: string | null;
}

export const AttendancePage: React.FC = () => {
  const { user } = useAuthStore();
  const [todayRecord, setTodayRecord] = useState<AttendanceRecord | null>(null);
  const [records, setRecords] = useState<AttendanceRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [punching, setPunching] = useState(false);
  const [correctionModalOpen, setCorrectionModalOpen] = useState(false);
  const [correctionDate, setCorrectionDate] = useState('');
  const [correctionReason, setCorrectionReason] = useState('');
  const [inTime, setInTime] = useState('');
  const [outTime, setOutTime] = useState('');
  const [message, setMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [todayRes, recordsRes] = await Promise.all([
        api.get('/attendance/today').catch(() => ({ data: null })),
        api.get('/attendance/records').catch(() => ({ data: [] }))
      ]);
      setTodayRecord(todayRes.data);
      setRecords(recordsRes.data);
    } catch (err: any) {
      console.error('Failed to load attendance', err);
    } finally {
      setLoading(false);
    }
  };

  const handlePunch = async (punchType: 'CLOCK_IN' | 'CLOCK_OUT') => {
    try {
      setPunching(true);
      setMessage(null);
      let latitude: number | undefined;
      let longitude: number | undefined;

      if (navigator.geolocation) {
        try {
          const pos = await new Promise<GeolocationPosition>((resolve, reject) => {
            navigator.geolocation.getCurrentPosition(resolve, reject, { timeout: 5000 });
          });
          latitude = pos.coords.latitude;
          longitude = pos.coords.longitude;
        } catch {
          // Fallback if denied
        }
      }

      const res = await api.post('/attendance/punch', {
        punch_type: punchType,
        latitude,
        longitude,
        device_info: navigator.userAgent
      });

      setTodayRecord(res.data);
      setMessage({
        text: `Successfully punched ${punchType === 'CLOCK_IN' ? 'In' : 'Out'}!`,
        type: 'success'
      });
      fetchData();
    } catch (err: any) {
      setMessage({
        text: extractErrorMessage(err, 'Punch failed. Please try again.'),
        type: 'error'
      });
    } finally {
      setPunching(false);
    }
  };

  const submitCorrection = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/attendance/corrections', {
        record_date: correctionDate,
        corrected_clock_in: inTime ? `${correctionDate}T${inTime}:00` : null,
        corrected_clock_out: outTime ? `${correctionDate}T${outTime}:00` : null,
        reason: correctionReason
      });
      setCorrectionModalOpen(false);
      setMessage({ text: 'Correction request submitted for approval', type: 'success' });
      setCorrectionReason('');
    } catch (err: any) {
      setMessage({ text: extractErrorMessage(err, 'Failed to submit correction'), type: 'error' });
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy">Attendance & Clock In</h1>
          <p className="text-text-muted text-sm mt-1">
            Real-time biometric & web punch logging, shifts, and regularization.
          </p>
        </div>
        <button
          onClick={() => setCorrectionModalOpen(true)}
          className="inline-flex items-center space-x-2 px-4 py-2 border border-border bg-white hover:bg-surface-secondary text-text-main text-sm font-medium rounded-lg shadow-xs transition-colors"
        >
          <FileEdit className="w-4 h-4 text-primary" />
          <span>Regularize / Correction</span>
        </button>
      </div>

      {message && (
        <div className={`p-4 rounded-xl border text-sm flex items-center space-x-2 ${
          message.type === 'success' 
            ? 'bg-green-50 border-green-200 text-green-800' 
            : 'bg-red-50 border-red-200 text-red-800'
        }`}>
          {message.type === 'success' ? <CheckCircle className="w-4 h-4 flex-shrink-0" /> : <AlertCircle className="w-4 h-4 flex-shrink-0" />}
          <span>{message.text}</span>
        </div>
      )}

      {/* Clock In / Out Action Card */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-1 bg-white p-6 rounded-2xl border border-border shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-text-muted">Web Punch</span>
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-blue-50 text-primary">
                {new Date().toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })}
              </span>
            </div>

            <div className="my-6 text-center">
              <div className="text-4xl font-extrabold text-navy tracking-tight">
                {new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })}
              </div>
              <p className="text-xs text-text-muted mt-1 flex items-center justify-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-primary" /> Standard Shift (09:30 AM - 06:30 PM)
              </p>
            </div>
          </div>

          <div className="space-y-3">
            {!todayRecord?.clock_in ? (
              <button
                onClick={() => handlePunch('CLOCK_IN')}
                disabled={punching}
                className="w-full py-3 px-4 bg-primary hover:bg-primary-hover text-white rounded-xl font-semibold shadow-xs flex items-center justify-center space-x-2 transition-colors disabled:opacity-50"
              >
                <Clock className="w-5 h-5" />
                <span>{punching ? 'Recording Punch...' : 'Clock In Now'}</span>
              </button>
            ) : !todayRecord?.clock_out ? (
              <button
                onClick={() => handlePunch('CLOCK_OUT')}
                disabled={punching}
                className="w-full py-3 px-4 bg-navy hover:bg-slate-800 text-white rounded-xl font-semibold shadow-xs flex items-center justify-center space-x-2 transition-colors disabled:opacity-50"
              >
                <Clock className="w-5 h-5" />
                <span>{punching ? 'Recording Punch...' : 'Clock Out Now'}</span>
              </button>
            ) : (
              <div className="p-3 bg-slate-50 border border-slate-200 text-slate-700 text-center rounded-xl text-sm font-medium">
                Day Completed ({todayRecord.total_hours} hrs)
              </div>
            )}

            <div className="text-xs text-text-muted text-center">
              Branch: <span className="font-medium text-navy">{user?.default_branch_id ? 'Assigned Branch' : 'All Branches'}</span>
            </div>
          </div>
        </div>

        {/* Today Summary */}
        <div className="md:col-span-2 bg-white p-6 rounded-2xl border border-border shadow-xs">
          <h2 className="text-base font-semibold text-navy mb-4">Today's Activity</h2>
          
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
            <div className="p-4 rounded-xl bg-surface-secondary border border-border">
              <span className="text-xs text-text-muted block">First In</span>
              <span className="text-lg font-bold text-navy mt-1 block">
                {todayRecord?.clock_in ? new Date(todayRecord.clock_in).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '--:--'}
              </span>
              {todayRecord?.is_late && (
                <span className="text-[11px] font-medium text-amber-600">Late by {todayRecord.late_minutes}m</span>
              )}
            </div>

            <div className="p-4 rounded-xl bg-surface-secondary border border-border">
              <span className="text-xs text-text-muted block">Last Out</span>
              <span className="text-lg font-bold text-navy mt-1 block">
                {todayRecord?.clock_out ? new Date(todayRecord.clock_out).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '--:--'}
              </span>
            </div>

            <div className="p-4 rounded-xl bg-surface-secondary border border-border">
              <span className="text-xs text-text-muted block">Total Hours</span>
              <span className="text-lg font-bold text-navy mt-1 block">
                {todayRecord?.total_hours || 0} hrs
              </span>
            </div>

            <div className="p-4 rounded-xl bg-surface-secondary border border-border">
              <span className="text-xs text-text-muted block">Status</span>
              <span className="text-lg font-bold text-navy mt-1 block">
                {todayRecord?.status || 'NOT PUNCHED'}
              </span>
            </div>
          </div>

          <div className="border-t border-border pt-4">
            <h3 className="text-xs font-semibold uppercase text-text-muted mb-2">Shift Policy</h3>
            <p className="text-xs text-text-muted leading-relaxed">
              Grace period is 15 minutes. Clock-in after 09:45 AM will automatically mark status as 'Late'.
              Working under 4 hours constitutes Half-Day unless regularization is approved by manager.
            </p>
          </div>
        </div>
      </div>

      {/* Attendance History */}
      <div className="bg-white rounded-2xl border border-border shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-border flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <History className="w-5 h-5 text-primary" />
            <h2 className="text-base font-semibold text-navy">Attendance Log</h2>
          </div>
          <span className="text-xs text-text-muted">Showing recent punches</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-surface-secondary text-text-muted text-xs uppercase font-medium border-b border-border">
              <tr>
                <th className="px-6 py-3">Date</th>
                <th className="px-6 py-3">Clock In</th>
                <th className="px-6 py-3">Clock Out</th>
                <th className="px-6 py-3">Hours</th>
                <th className="px-6 py-3">Late Duration</th>
                <th className="px-6 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-text-muted">
                    Loading records...
                  </td>
                </tr>
              ) : records.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-text-muted">
                    No attendance records logged yet.
                  </td>
                </tr>
              ) : (
                records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-6 py-3.5 font-medium text-navy">{r.work_date}</td>
                    <td className="px-6 py-3.5 text-text-muted">
                      {r.clock_in ? new Date(r.clock_in).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '-'}
                    </td>
                    <td className="px-6 py-3.5 text-text-muted">
                      {r.clock_out ? new Date(r.clock_out).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '-'}
                    </td>
                    <td className="px-6 py-3.5 font-medium text-navy">{r.total_hours} hrs</td>
                    <td className="px-6 py-3.5">
                      {r.is_late ? (
                        <span className="text-xs font-semibold text-amber-600 bg-amber-50 px-2 py-0.5 rounded-full">
                          +{r.late_minutes} mins
                        </span>
                      ) : (
                        <span className="text-xs text-text-subtle">On Time</span>
                      )}
                    </td>
                    <td className="px-6 py-3.5">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        r.status === 'PRESENT' ? 'bg-green-100 text-green-800' :
                        r.status === 'HALF_DAY' ? 'bg-amber-100 text-amber-800' :
                        'bg-red-100 text-red-800'
                      }`}>
                        {r.status}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Regularization Modal */}
      {correctionModalOpen && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-border">
            <h3 className="text-lg font-bold text-navy mb-2">Request Attendance Correction</h3>
            <p className="text-xs text-text-muted mb-4">
              Regularize missing punches or punch-in delays for manager approval.
            </p>

            <form onSubmit={submitCorrection} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-text-main mb-1">Date</label>
                <input
                  type="date"
                  required
                  value={correctionDate}
                  onChange={(e) => setCorrectionDate(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-text-main mb-1">Corrected Clock In</label>
                  <input
                    type="time"
                    value={inTime}
                    onChange={(e) => setInTime(e.target.value)}
                    className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-text-main mb-1">Corrected Clock Out</label>
                  <input
                    type="time"
                    value={outTime}
                    onChange={(e) => setOutTime(e.target.value)}
                    className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-text-main mb-1">Reason for Regularization</label>
                <textarea
                  required
                  rows={3}
                  value={correctionReason}
                  onChange={(e) => setCorrectionReason(e.target.value)}
                  placeholder="e.g. Biometric device failure, on client site visit..."
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                />
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setCorrectionModalOpen(false)}
                  className="px-4 py-2 border border-border text-sm font-medium rounded-lg hover:bg-surface-secondary text-text-muted"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary text-white text-sm font-medium rounded-lg hover:bg-primary-hover shadow-xs"
                >
                  Submit Request
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
