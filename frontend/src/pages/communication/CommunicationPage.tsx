import React, { useEffect, useRef, useState } from 'react';
import { MessageSquare, Send, Hash, Pin, Plus, Trash2 } from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';
import api from '../../services/api';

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
    user?.roles?.some((r) => ['Founder', 'Super Admin', 'System Admin', 'HR Manager', 'HR', 'Branch Manager', 'Project Manager', 'Sales Manager', 'Team Lead', 'Team Leader'].includes(r))
  );
  const [commSection, setCommSection] = useState<'announcements' | 'private_channels'>('announcements');
  const [privateChannels, setPrivateChannels] = useState<any[]>([]);
  const [activePrivateChannel, setActivePrivateChannel] = useState<string | null>(null);
  const [privateMessages, setPrivateMessages] = useState<any[]>([]);
  const [newPrivateChannelName, setNewPrivateChannelName] = useState('');
  const [newPrivateMsg, setNewPrivateMsg] = useState('');
  const [activeChannel, setActiveChannel] = useState('ch-general');
  const [channels, setChannels] = useState([
    { id: 'all-company', label: 'announcements', count: 2 },
    { id: 'eng', label: 'engineering-ai', count: 0 },
    { id: 'sales', label: 'sales-growth', count: 5 },
    { id: 'chennai', label: 'chennai-hq-hub', count: 0 },
    { id: 'cbe', label: 'coimbatore-hub', count: 1 },
  ]);
  const [newChannelName, setNewChannelName] = useState('');
  const [newTitle, setNewTitle] = useState('');
  const [newContent, setNewContent] = useState('');
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const apiUrl = import.meta.env.VITE_API_URL || 'https://fastapi-backend-production-d56af28a.up.railway.app';
    const token = localStorage.getItem('access_token') || '';
    if (!token) return;
    const wsUrl = apiUrl.replace(/^http/, 'ws') + `/ws/updates?token=${encodeURIComponent(token)}`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;
    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === 'NEW_ANNOUNCEMENT' && msg.payload) {
          setAnnouncements((prev) => (prev.some((a) => a.id === msg.payload.id) ? prev : [msg.payload, ...prev]));
        } else if (msg.type === 'CHANNEL_CREATED' && msg.payload) {
          setChannels((prev) => (prev.some((c) => c.id === msg.payload.id) ? prev : [...prev, msg.payload]));
        } else if (msg.type === 'CHANNEL_DELETED' && msg.id) {
          setChannels((prev) => prev.filter((c) => c.id !== msg.id));
        }
      } catch {
        // Ignore malformed ws frames
      }
    };
    return () => ws.close();
  }, []);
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

  useEffect(() => {
    api.get('/communication/channels').then((res) => {
      const items = Array.isArray(res.data) ? res.data : (res.data?.items || []);
      if (items.length > 0) {
        setChannels(items.map((c: any) => ({ id: c.id, label: c.name, count: 0 })));
      }
    }).catch(() => {});
  }, []);

  useEffect(() => {
    api.get('/communication/announcements', { params: { channel_id: activeChannel } }).then((res) => {
      const items = Array.isArray(res.data) ? res.data : (res.data?.items || []);
      setAnnouncements(items);
    }).catch(() => {});
  }, [activeChannel]);

  useEffect(() => {
    if (commSection === 'private_channels') {
      api.get('/communication/private-channels').then((res) => {
        const items = res.data?.items || [];
        setPrivateChannels(items);
        if (items.length > 0 && !activePrivateChannel) {
          setActivePrivateChannel(items[0].id);
        }
      }).catch(() => {});
    }
  }, [commSection]);

  useEffect(() => {
    if (commSection === 'private_channels' && activePrivateChannel) {
      api.get(`/communication/private-channels/${activePrivateChannel}/messages`).then((res) => {
        setPrivateMessages(res.data?.items || []);
      }).catch(() => {});
    }
  }, [commSection, activePrivateChannel]);

  const handlePostAnnouncement = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !newContent.trim()) return;
    const fd = new FormData();
    fd.append('title', newTitle.trim());
    fd.append('content', newContent.trim());
    fd.append('channel_id', activeChannel);
    const chObj = channels.find((c) => c.id === activeChannel);
    fd.append('channel_name', chObj?.label || 'general');
    try {
      const res = await api.post('/communication/announcements', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
      const created: Announcement = {
        id: res.data?.id || `ann-${Date.now()}`,
        title: newTitle.trim(),
        author: user?.email || 'Authorized Admin',
        department: user?.roles?.[0] || 'Management',
        date: 'Just now',
        content: newContent.trim(),
        isPinned: false,
      };
      setAnnouncements((prev) => [created, ...(Array.isArray(prev) ? prev : [])]);
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'NEW_ANNOUNCEMENT', payload: created }));
      }
      setNewTitle('');
      setNewContent('');
    } catch {
      // Keep form values on error
    }
  };

  const handleCreateChannel = (e: React.FormEvent) => {
    e.preventDefault();
    const clean = newChannelName.trim().toLowerCase().replace(/[^a-z0-9-]/g, '-');
    if (!clean) return;
    const ch = { id: `ch-${Date.now()}`, label: clean, count: 0 };
    setChannels((prev) => [...prev, ch]);
    wsRef.current?.send(JSON.stringify({ type: 'CHANNEL_CREATED', payload: ch }));
    setNewChannelName('');
  };

  const handleDeleteChannel = (id: string) => {
    setChannels((prev) => prev.filter((c) => c.id !== id));
    if (activeChannel === id) setActiveChannel('all-company');
    wsRef.current?.send(JSON.stringify({ type: 'CHANNEL_DELETED', id }));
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
            Company-wide broadcasts, department discussion feeds, and strictly private employee channels.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setCommSection('announcements')}
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold ${commSection === 'announcements' ? 'bg-primary text-white' : 'bg-white border border-border text-text-muted'}`}
          >
            Company Announcements
          </button>
          <button
            type="button"
            onClick={() => setCommSection('private_channels')}
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold ${commSection === 'private_channels' ? 'bg-primary text-white' : 'bg-white border border-border text-text-muted'}`}
          >
            Private Channels
          </button>
        </div>
      </div>

      {commSection === 'private_channels' && (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          <div className="bg-white rounded-xl border border-border p-4 space-y-3">
            <h3 className="text-xs font-bold text-navy uppercase tracking-wider">My Private Channels</h3>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newPrivateChannelName.trim()) return;
                const res = await api.post('/communication/private-channels', { name: newPrivateChannelName.trim() });
                setPrivateChannels((prev) => [res.data, ...prev]);
                setActivePrivateChannel(res.data.id);
                setNewPrivateChannelName('');
              }}
              className="flex gap-2"
            >
              <input
                value={newPrivateChannelName}
                onChange={(e) => setNewPrivateChannelName(e.target.value)}
                placeholder="New private channel..."
                className="w-full px-2.5 py-1.5 text-xs border border-border rounded-lg"
              />
              <button type="submit" className="px-2.5 py-1.5 bg-primary text-white rounded-lg text-xs font-semibold">Create</button>
            </form>
            <div className="space-y-1">
              {privateChannels.length === 0 ? (
                <p className="text-xs text-text-muted py-2">No private channels yet.</p>
              ) : (
                privateChannels.map((ch) => (
                  <button
                    key={ch.id}
                    type="button"
                    onClick={() => setActivePrivateChannel(ch.id)}
                    className={`w-full text-left px-3 py-2 rounded-lg text-xs font-semibold ${activePrivateChannel === ch.id ? 'bg-primary/10 text-primary' : 'text-text-main hover:bg-surface-secondary'}`}
                  >
                    🔒 {ch.name}
                  </button>
                ))
              )}
            </div>
          </div>

          <div className="lg:col-span-3 bg-white rounded-xl border border-border p-4 flex flex-col justify-between min-h-[360px]">
            <div className="space-y-3 overflow-y-auto max-h-[320px]">
              {!activePrivateChannel ? (
                <p className="text-xs text-text-muted">Select or create a private channel to start chatting.</p>
              ) : privateMessages.length === 0 ? (
                <p className="text-xs text-text-muted">No messages in this private channel yet.</p>
              ) : (
                privateMessages.map((m) => (
                  <div key={m.id} className="p-2.5 rounded-lg bg-surface-secondary text-xs">
                    <div className="font-semibold text-navy">{m.sender_email}</div>
                    {m.content && <div className="text-text-main mt-0.5">{m.content}</div>}
                    {m.has_media && <div className="text-[11px] text-primary mt-1">📎 {m.media_type} attachment</div>}
                  </div>
                ))
              )}
            </div>
            {activePrivateChannel && (
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!newPrivateMsg.trim()) return;
                  const fd = new FormData();
                  fd.append('content', newPrivateMsg.trim());
                  const res = await api.post(`/communication/private-channels/${activePrivateChannel}/messages`, fd, { headers: { 'Content-Type': 'multipart/form-data' } });
                  setPrivateMessages((prev) => [...prev, { ...res.data, sender_email: user?.email }]);
                  setNewPrivateMsg('');
                }}
                className="flex gap-2 pt-3 border-t border-border mt-3"
              >
                <input
                  value={newPrivateMsg}
                  onChange={(e) => setNewPrivateMsg(e.target.value)}
                  placeholder="Write a message to this private channel..."
                  className="w-full px-3 py-2 text-xs border border-border rounded-lg"
                />
                <button type="submit" className="px-4 py-2 bg-primary text-white rounded-lg text-xs font-semibold">Send</button>
              </form>
            )}
          </div>
        </div>
      )}

      {commSection === 'announcements' && (
      <>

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
          {canPostAnnouncement && (
            <form onSubmit={handleCreateChannel} className="flex items-center space-x-1.5">
              <input
                type="text"
                value={newChannelName}
                onChange={(e) => setNewChannelName(e.target.value)}
                placeholder="new-channel"
                className="flex-1 min-w-0 px-2.5 py-1.5 text-xs border border-border rounded-lg focus:outline-none focus:ring-1 focus:ring-primary"
              />
              <button
                type="submit"
                title="Create Channel"
                className="p-1.5 rounded-lg bg-primary text-white hover:bg-primary-hover transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
            </form>
          )}
          <div className="space-y-1">
            {(Array.isArray(channels) ? channels : []).map((c) => (
              <div
                key={c.id}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
                  activeChannel === c.id
                    ? 'bg-primary-light text-primary font-semibold'
                    : 'text-gray-600 hover:bg-gray-50'
                }`}
              >
                <button
                  type="button"
                  onClick={() => setActiveChannel(c.id)}
                  className="flex items-center space-x-2 flex-1 text-left truncate"
                >
                  <Hash className="w-3.5 h-3.5 flex-shrink-0" />
                  <span className="truncate">{c.label}</span>
                </button>
                {canPostAnnouncement && c.id !== 'all-company' && (
                  <button
                    type="button"
                    onClick={() => handleDeleteChannel(c.id)}
                    title="Delete Channel"
                    className="text-gray-400 hover:text-red-600 ml-1"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Right Feed */}
        <div className="md:col-span-3 space-y-4">
          {(Array.isArray(announcements) ? announcements : []).map((ann) => (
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
      </>
      )}
    </div>
  );
};
