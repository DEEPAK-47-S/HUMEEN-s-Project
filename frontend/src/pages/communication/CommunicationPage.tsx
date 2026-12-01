import React, { useState } from 'react';
import { MessageSquare, Send, Hash, Pin } from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';

interface Announcement {
  id: string;
  title: string;
  author: string;
  department: string;
  date: string;
  content: string;
  isPinned: boolean;
}

export const CommunicationPage: React.FC = () => {
  const { user } = useAuthStore();
  const canPostAnnouncement = Boolean(
    user?.roles?.some((r) => ['Founder', 'Super Admin', 'HR Manager', 'Branch Manager'].includes(r))
  );
  const [activeChannel, setActiveChannel] = useState('all-company');
  const [newTitle, setNewTitle] = useState('');
  const [newContent, setNewContent] = useState('');
  const [announcements, setAnnouncements] = useState<Announcement[]>([
    {
      id: 'ann-1',
      title: 'HUMEEN OS Q4 2026 Milestone Release Celebration 🎉',
      author: 'Founder & CEO Office',
      department: 'Executive Management',
      date: 'Today at 10:30 AM',
      content: 'Congratulations team! Both Chennai and Coimbatore offices have successfully hit our autonomous workflow targets. All teams are invited to the cross-branch hybrid town hall this Friday.',
      isPinned: true,
    },
    {
      id: 'ann-2',
      title: 'New Health Insurance & Wellness Policy Rollout',
      author: 'J. Anitha (HR Lead)',
      department: 'People Operations',
      date: 'Yesterday at 4:15 PM',
      content: 'All Chennai and Coimbatore team members can now access upgraded medical insurance cards via the Document Vault tab. Contact HR for dependent coverage enrollment.',
      isPinned: false,
    },
  ]);

  const handlePostAnnouncement = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !newContent.trim()) return;
    const item: Announcement = {
      id: `ann-${Date.now()}`,
      title: newTitle.trim(),
      author: user?.email || 'Authorized Admin',
      department: user?.roles?.[0] || 'Management',
      date: 'Just now',
      content: newContent.trim(),
      isPinned: false,
    };
    setAnnouncements((prev) => [item, ...prev]);
    setNewTitle('');
    setNewContent('');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <MessageSquare className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Communication & Enterprise Channels</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Company-wide broadcasts, department discussion feeds, and asynchronous collaboration.
          </p>
        </div>
      </div>

      {canPostAnnouncement && (
        <form onSubmit={handlePostAnnouncement} className="bg-white border border-border rounded-xl p-4 shadow-xs space-y-3">
          <div className="text-xs font-bold text-navy">Post Company / Branch Announcement</div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input
              type="text"
              required
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="Announcement title..."
              className="px-3 py-2 text-xs border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            />
            <input
              type="text"
              required
              value={newContent}
              onChange={(e) => setNewContent(e.target.value)}
              placeholder="Write announcement message..."
              className="sm:col-span-2 px-3 py-2 text-xs border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>
          <div className="flex justify-end">
            <button
              type="submit"
              className="inline-flex items-center space-x-1.5 px-4 py-2 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-bold transition-colors"
            >
              <Send className="w-3.5 h-3.5" />
              <span>Publish Announcement</span>
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* Left Channels List */}
        <div className="bg-white border border-border rounded-xl p-4 shadow-xs space-y-4">
          <div className="text-xs font-semibold text-text-muted uppercase px-2">Channels</div>
          <div className="space-y-1">
            {[
              { id: 'all-company', name: 'announcements', unread: 2 },
              { id: 'eng-general', name: 'engineering-ai', unread: 0 },
              { id: 'sales-leads', name: 'sales-growth', unread: 5 },
              { id: 'chennai-hq', name: 'chennai-hq-hub', unread: 0 },
              { id: 'cbe-hub', name: 'coimbatore-hub', unread: 1 },
            ].map((c) => (
              <button
                key={c.id}
                onClick={() => setActiveChannel(c.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
                  activeChannel === c.id
                    ? 'bg-primary-light text-primary font-semibold'
                    : 'text-gray-600 hover:bg-gray-50'
                }`}
              >
                <div className="flex items-center space-x-2">
                  <Hash className="w-4 h-4 text-gray-400" />
                  <span>{c.name}</span>
                </div>
                {c.unread > 0 && (
                  <span className="px-1.5 py-0.2 bg-primary text-white text-[10px] font-bold rounded-full">
                    {c.unread}
                  </span>
                )}
              </button>
            ))}
          </div>
        </div>

        {/* Right Feed */}
        <div className="md:col-span-3 space-y-4">
          {announcements.map((ann) => (
            <div key={ann.id} className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center space-x-2">
                    {ann.isPinned && <Pin className="w-4 h-4 text-primary fill-primary" />}
                    <h3 className="text-base font-bold text-gray-900">{ann.title}</h3>
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    Posted by <span className="font-semibold text-gray-700">{ann.author}</span> • {ann.department} • {ann.date}
                  </div>
                </div>
              </div>
              <p className="text-sm text-gray-700 leading-relaxed bg-gray-50 p-4 rounded-lg">
                {ann.content}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
