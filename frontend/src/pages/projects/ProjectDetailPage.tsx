import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../../services/api';
import { extractErrorMessage } from '../../utils/errors';
import {
  KanbanSquare, List, Calendar as CalendarIcon, BarChart3,
  Plus, Clock, AlertCircle, ArrowLeft, CheckCircle2
} from 'lucide-react';

interface Task {
  id: string;
  title: string;
  description?: string;
  priority: string;
  status: string;
  start_date?: string;
  due_date?: string;
  estimated_hours: number;
  actual_hours: number;
  completion_pct: number;
  is_overdue: boolean;
}

const KANBAN_COLUMNS = ['Not Started', 'In Progress', 'Under Review', 'Completed'];

export const ProjectDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [view, setView] = useState<'kanban' | 'list' | 'calendar' | 'gantt'>('kanban');
  const [project, setProject] = useState<any>(null);
  const [profitability, setProfitability] = useState<any>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [gantt, setGantt] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const [showAddTask, setShowAddTask] = useState(false);
  const [taskForm, setTaskForm] = useState({
    title: '',
    priority: 'Medium',
    start_date: new Date().toISOString().slice(0, 10),
    due_date: '',
    estimated_hours: '8',
  });

  const loadAll = async () => {
    if (!id) return;
    setLoading(true);
    try {
      const [detailRes, tasksRes, ganttRes] = await Promise.all([
        api.get(`/projects/${id}`),
        api.get<Task[]>(`/projects/${id}/tasks`),
        api.get(`/projects/${id}/gantt`),
      ]);
      setProject(detailRes.data.project);
      setProfitability(detailRes.data.profitability);
      setTasks(tasksRes.data);
      setGantt(ganttRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [id]);

  const handleStatusChange = async (taskId: string, newStatus: string) => {
    try {
      await api.patch(`/tasks/${taskId}`, { status: newStatus });
      loadAll();
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post(`/projects/${id}/tasks`, {
        ...taskForm,
        estimated_hours: parseFloat(taskForm.estimated_hours) || 0,
        due_date: taskForm.due_date || null,
      });
      setShowAddTask(false);
      setTaskForm({ title: '', priority: 'Medium', start_date: new Date().toISOString().slice(0, 10), due_date: '', estimated_hours: '8' });
      loadAll();
    } catch (err: any) {
      alert(extractErrorMessage(err, 'Error adding task'));
    }
  };

  const handleLogHours = async (taskId: string) => {
    const hrs = prompt('Enter hours worked:', '2');
    if (!hrs) return;
    try {
      await api.post(`/tasks/${taskId}/time-entries`, { hours: parseFloat(hrs) });
      loadAll();
    } catch (err: any) {
      alert(extractErrorMessage(err, 'Could not log hours'));
    }
  };

  if (loading || !project) {
    return <div className="p-8 text-center text-xs text-text-muted">Loading project workspace...</div>;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-border rounded-xl p-6 shadow-xs">
        <Link to="/projects" className="inline-flex items-center space-x-1 text-xs text-primary hover:underline mb-3">
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Projects</span>
        </Link>
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-xl font-bold text-navy">{project.name}</h1>
              <span className="px-2 py-0.5 rounded bg-blue-50 text-primary text-[11px] font-semibold">
                {project.progress}% Complete
              </span>
            </div>
            <p className="text-xs text-text-muted mt-1">
              Budget: ₹{Number(profitability?.revenue || 0).toLocaleString()} &bull; Profit Margin: {profitability?.margin_pct || 0}%
            </p>
          </div>

          <button
            onClick={() => setShowAddTask(true)}
            className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-xs font-semibold shadow-xs"
          >
            <Plus className="w-4 h-4" />
            <span>Add Task</span>
          </button>
        </div>
      </div>

      {/* View Switcher */}
      <div className="flex space-x-2">
        {[
          { id: 'kanban', label: 'Kanban Board', icon: KanbanSquare },
          { id: 'list', label: 'List View', icon: List },
          { id: 'calendar', label: 'Calendar View', icon: CalendarIcon },
          { id: 'gantt', label: 'Gantt Timeline', icon: BarChart3 },
        ].map((v) => (
          <button
            key={v.id}
            onClick={() => setView(v.id as any)}
            className={`inline-flex items-center space-x-1.5 px-4 py-2 rounded-lg text-xs font-semibold transition-colors ${
              view === v.id ? 'bg-primary text-white' : 'bg-white border border-border text-text-muted hover:text-text-main'
            }`}
          >
            <v.icon className="w-3.5 h-3.5" />
            <span>{v.label}</span>
          </button>
        ))}
      </div>

      {/* 1. KANBAN BOARD */}
      {view === 'kanban' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {KANBAN_COLUMNS.map((col) => {
            const colTasks = tasks.filter((t) => t.status === col || (col === 'Not Started' && t.status === 'Assigned'));
            return (
              <div
                key={col}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  const taskId = e.dataTransfer.getData('taskId');
                  if (taskId) handleStatusChange(taskId, col);
                }}
                className="bg-surface-tertiary border border-border rounded-xl p-3 min-h-[300px]"
              >
                <div className="flex items-center justify-between mb-3 px-1">
                  <span className="text-xs font-bold text-navy">{col}</span>
                  <span className="text-[10px] bg-white border border-border px-1.5 py-0.5 rounded font-semibold">
                    {colTasks.length}
                  </span>
                </div>
                <div className="space-y-2.5">
                  {colTasks.map((t) => (
                    <div
                      key={t.id}
                      draggable
                      onDragStart={(e) => e.dataTransfer.setData('taskId', t.id)}
                      className="bg-white border border-border rounded-lg p-3 shadow-xs cursor-grab hover:border-primary"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <span className="text-xs font-semibold text-text-main">{t.title}</span>
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-blue-50 text-primary font-medium">
                          {t.priority}
                        </span>
                      </div>
                      <div className="flex items-center justify-between mt-3 pt-2 border-t border-border text-[11px] text-text-muted">
                        <span className="flex items-center space-x-1">
                          <Clock className="w-3 h-3" />
                          <span>{t.actual_hours}/{t.estimated_hours}h</span>
                        </span>
                        {t.is_overdue && (
                          <span className="text-red-600 font-semibold flex items-center space-x-0.5">
                            <AlertCircle className="w-3 h-3" />
                            <span>Overdue</span>
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* 2. LIST VIEW */}
      {view === 'list' && (
        <div className="bg-white border border-border rounded-xl overflow-hidden shadow-xs">
          <table className="w-full text-left text-xs">
            <thead className="bg-surface-secondary text-text-muted font-semibold uppercase border-b border-border">
              <tr>
                <th className="py-3 px-4">Task</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Priority</th>
                <th className="py-3 px-4">Due Date</th>
                <th className="py-3 px-4">Hours</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {tasks.map((t) => (
                <tr key={t.id} className="hover:bg-surface-secondary/50">
                  <td className="py-3 px-4 font-semibold text-text-main">{t.title}</td>
                  <td className="py-3 px-4">
                    <select
                      value={t.status}
                      onChange={(e) => handleStatusChange(t.id, e.target.value)}
                      className="border border-border rounded px-2 py-1 bg-white text-xs"
                    >
                      {KANBAN_COLUMNS.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </td>
                  <td className="py-3 px-4">{t.priority}</td>
                  <td className="py-3 px-4">{t.due_date || '-'}</td>
                  <td className="py-3 px-4">{t.actual_hours} / {t.estimated_hours}h</td>
                  <td className="py-3 px-4 text-right">
                    <button onClick={() => handleLogHours(t.id)} className="text-primary hover:underline font-semibold">
                      + Log Time
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* 3. CALENDAR VIEW */}
      {view === 'calendar' && (
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs">
          <h3 className="text-sm font-bold text-navy mb-4">Scheduled Task Deadlines</h3>
          <div className="space-y-2">
            {tasks.map((t) => (
              <div key={t.id} className="flex items-center justify-between p-3 rounded-lg bg-surface-secondary border border-border text-xs">
                <div className="flex items-center space-x-3">
                  <span className="font-mono font-semibold text-primary bg-white px-2 py-1 rounded border border-border">
                    {t.due_date || 'No Date'}
                  </span>
                  <span className="font-semibold text-text-main">{t.title}</span>
                </div>
                <span className="px-2 py-0.5 rounded bg-blue-50 text-primary font-semibold">{t.status}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4. GANTT CHART VIEW */}
      {view === 'gantt' && gantt && (
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs">
          <h3 className="text-sm font-bold text-navy mb-4">Project Gantt Timeline & Dependencies</h3>
          <div className="space-y-3">
            {gantt.tasks.map((gt: any) => (
              <div key={gt.id} className="space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="font-semibold text-text-main">{gt.title}</span>
                  <span className="text-text-muted">{gt.start_date || 'TBD'} → {gt.due_date || 'TBD'} ({gt.completion_pct}%)</span>
                </div>
                <div className="w-full bg-slate-100 h-5 rounded-md overflow-hidden relative border border-border">
                  <div
                    className={`h-full ${gt.status === 'Completed' ? 'bg-emerald-500' : 'bg-primary'} transition-all`}
                    style={{ width: `${Math.max(10, gt.completion_pct)}%` }}
                  ></div>
                </div>
              </div>
            ))}
            {gantt.dependencies.length > 0 && (
              <div className="mt-4 pt-3 border-t border-border text-xs text-text-muted">
                Active Dependencies: {gantt.dependencies.length} Finish-to-Start link(s) enforced.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Add Task Modal */}
      {showAddTask && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl border border-border max-w-md w-full p-6 shadow-lg">
            <h2 className="text-base font-bold text-navy mb-4">Add Project Task</h2>
            <form onSubmit={handleCreateTask} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold mb-1">Task Title *</label>
                <input
                  required
                  value={taskForm.title}
                  onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold mb-1">Priority</label>
                  <select
                    value={taskForm.priority}
                    onChange={(e) => setTaskForm({ ...taskForm, priority: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg bg-white"
                  >
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                    <option value="Urgent">Urgent</option>
                  </select>
                </div>
                <div>
                  <label className="block font-semibold mb-1">Est. Hours</label>
                  <input
                    type="number"
                    value={taskForm.estimated_hours}
                    onChange={(e) => setTaskForm({ ...taskForm, estimated_hours: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold mb-1">Start Date</label>
                  <input
                    type="date"
                    value={taskForm.start_date}
                    onChange={(e) => setTaskForm({ ...taskForm, start_date: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg"
                  />
                </div>
                <div>
                  <label className="block font-semibold mb-1">Due Date</label>
                  <input
                    type="date"
                    value={taskForm.due_date}
                    onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg"
                  />
                </div>
              </div>
              <div className="flex justify-end space-x-2 pt-3">
                <button type="button" onClick={() => setShowAddTask(false)} className="px-4 py-2 border border-border rounded-lg">
                  Cancel
                </button>
                <button type="submit" className="px-4 py-2 bg-primary text-white rounded-lg font-semibold">
                  Create Task
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
