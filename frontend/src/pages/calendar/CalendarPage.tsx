import React, { useState } from 'react';
import { Calendar as CalendarIcon, Clock, Users, Video, Plus, CheckSquare } from 'lucide-react';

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
  const meetings: Meeting[] = [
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
          onClick={() => alert('Schedule Meeting: Calendar invitation module opened.')}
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
    </div>
  );
};
