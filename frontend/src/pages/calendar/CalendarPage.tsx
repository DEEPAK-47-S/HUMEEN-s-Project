import React, { useState, useEffect } from 'react';
import { Calendar as CalendarIcon, Clock, Users, Video, Plus, CheckSquare, X } from 'lucide-react';

interface Meeting {
  id: string;
  title: string;
  organizer: string;
  time: string;
  duration: string;
  attendeesCount: number;
  meetLink: string;
  branch: string;
  agenda: string;
}

export const CalendarPage: React.FC = () => {
  const defaultMeetings: Meeting[] = [
    {
      id: 'mt-01',
      title: 'Founder Daily Operations & AI Sync',
      organizer: 'Founder Office',
      time: '10:00 AM - 10:30 AM',
      duration: '30 mins',
      attendeesCount: 6,
      meetLink: 'https://meet.google.com/hum-lead-sync',
      branch: 'Cross-Branch (Virtual)',
      agenda: 'Review autonomous workflow execution rate and customer onboarding status.',
    },
    {
      id: 'mt-02',
      title: 'Sprint 24 Backlog Refinement & Architecture Review',
      organizer: 'S. Ramanathan (Eng Lead)',
      time: '02:30 PM - 03:30 PM',
      duration: '60 mins',
      attendeesCount: 12,
      meetLink: 'https://meet.google.com/hum-eng-sprint',
      branch: 'Chennai HQ & Remote',
      agenda: 'Microservices scaling, OpenAI WebRTC voice latency optimization, and SQLite fallback checks.',
    },
    {
      id: 'mt-03',
      title: 'Coimbatore Hub Enterprise Client Pitch Rehearsal',
      organizer: 'M. Vignesh (Sales Lead)',
      time: '04:30 PM - 05:15 PM',
      duration: '45 mins',
      attendeesCount: 4,
      meetLink: 'https://meet.google.com/hum-cbe-sales',
      branch: 'Coimbatore Hub',
      agenda: 'Rehearse Tamil/English bilingual sales presentation for Kovai Precision Textiles.',
    },
  ];

  const [meetings, setMeetings] = useState<Meeting[]>(() => {
    try {
      const saved = localStorage.getItem('humeen_calendar_meetings');
      return saved ? JSON.parse(saved) : defaultMeetings;
    } catch {
      return defaultMeetings;
    }
  });
  const [showModal, setShowModal] = useState(false);
  const [title, setTitle] = useState('');
  const [branch, setBranch] = useState('Chennai HQ & Remote');
  const [time, setTime] = useState('11:00 AM - 11:30 AM (30 mins)');
  const [organizer, setOrganizer] = useState('Management');
  const [agenda, setAgenda] = useState('');

  useEffect(() => {
    const ch = new BroadcastChannel('humeen_meetings');
    ch.onmessage = (e) => {
      if (Array.isArray(e.data)) setMeetings(e.data);
    };
    return () => ch.close();
  }, []);

  const handleCreateMeeting = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    const newM: Meeting = {
      id: `m-${Date.now()}`,
      title: title.trim(),
      time: time.trim() || '11:00 AM - 11:30 AM',
      duration: '30 mins',
      attendeesCount: 5,
      organizer: organizer.trim() || 'Management',
      branch,
      meetLink: 'https://meet.google.com/new',
      agenda: agenda.trim() || 'Scheduled corporate sync',
    };
    const updated = [newM, ...meetings];
    setMeetings(updated);
    localStorage.setItem('humeen_calendar_meetings', JSON.stringify(updated));
    new BroadcastChannel('humeen_meetings').postMessage(updated);
    setTitle('');
    setAgenda('');
    setShowModal(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <CalendarIcon className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Meetings & Corporate Calendar</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Coordinated schedules across Chennai HQ & Coimbatore, video conferencing links, and action items.
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
        >
          <Plus className="w-4 h-4" />
          <span>Schedule Meeting</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {meetings.map((m) => (
          <div key={m.id} className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4">
            <div className="flex items-start justify-between">
              <div>
                <span className="text-xs font-semibold text-primary uppercase">{m.branch}</span>
                <h3 className="text-lg font-bold text-gray-900 mt-1">{m.title}</h3>
                <div className="text-xs text-gray-500 mt-0.5">Organized by {m.organizer}</div>
              </div>
            </div>

            <div className="space-y-2 text-xs text-gray-600 bg-gray-50 p-3 rounded-lg">
              <div className="flex items-center space-x-2 font-medium text-gray-900">
                <Clock className="w-4 h-4 text-primary" />
                <span>{m.time} ({m.duration})</span>
              </div>
              <div className="flex items-center space-x-2">
                <Users className="w-4 h-4 text-gray-400" />
                <span>{m.attendeesCount} Confirmed Attendees</span>
              </div>
              <div className="text-gray-700 pt-1 border-t border-gray-200">
                <span className="font-semibold text-gray-900">Agenda: </span>
                {m.agenda}
              </div>
            </div>

            <a
              href={m.meetLink}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center justify-center space-x-2 w-full bg-primary-light hover:bg-primary hover:text-white text-primary px-4 py-2 rounded-lg text-xs font-semibold transition-colors"
            >
              <Video className="w-4 h-4" />
              <span>Join Google Meet</span>
            </a>
          </div>
        ))}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <form onSubmit={handleCreateMeeting} className="bg-white border border-border rounded-xl p-5 w-full max-w-md space-y-3 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-navy">Schedule New Meeting</h3>
              <button type="button" onClick={() => setShowModal(false)} className="text-text-muted hover:text-navy">
                <X className="w-4 h-4" />
              </button>
            </div>
            <input
              type="text"
              required
              placeholder="Meeting Title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-border rounded-lg"
            />
            <select
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-border rounded-lg"
            >
              <option value="Chennai HQ & Remote">Chennai HQ & Remote</option>
              <option value="Coimbatore Hub">Coimbatore Hub</option>
              <option value="Cross-Branch (Virtual)">Cross-Branch (Virtual)</option>
            </select>
            <input
              type="text"
              placeholder="Time (e.g. 11:00 AM - 11:30 AM)"
              value={time}
              onChange={(e) => setTime(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-border rounded-lg"
            />
            <input
              type="text"
              placeholder="Organizer"
              value={organizer}
              onChange={(e) => setOrganizer(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-border rounded-lg"
            />
            <textarea
              placeholder="Agenda"
              value={agenda}
              onChange={(e) => setAgenda(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-border rounded-lg"
              rows={2}
            />
            <div className="flex justify-end space-x-2 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="px-3 py-1.5 text-xs border border-border rounded-lg">
                Cancel
              </button>
              <button type="submit" className="px-3 py-1.5 text-xs bg-primary text-white rounded-lg font-semibold">
                Save Meeting
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
