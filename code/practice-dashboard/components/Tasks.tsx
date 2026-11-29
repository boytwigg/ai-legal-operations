import React from 'react';
import { CheckCircle2, Circle, Clock, AlertOctagon, Calendar, ListTodo } from 'lucide-react';
import type { TaskRecord } from '../types';

interface TasksProps {
  tasks: TaskRecord[];
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function daysUntil(dateStr: string | null): number | null {
  if (!dateStr) return null;
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return null;
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  d.setHours(0, 0, 0, 0);
  return Math.ceil((d.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));
}

const priorityBadge = (priority: string): string => {
  switch (priority) {
    case 'Critical': return 'badge-error';
    case 'High': return 'badge-warning';
    case 'Medium': return 'badge-info';
    case 'Low': return 'badge-ghost';
    default: return 'badge-ghost';
  }
};

const STATUS_CONFIG: Record<string, { icon: React.ReactNode; label: string }> = {
  'Not Started': { icon: <Circle size={16} className="text-base-content/40" />, label: 'Not Started' },
  'In Progress': { icon: <Clock size={16} className="text-info" />, label: 'In Progress' },
  'Blocked': { icon: <AlertOctagon size={16} className="text-error" />, label: 'Blocked' },
  'Completed': { icon: <CheckCircle2 size={16} className="text-success" />, label: 'Completed' },
};

const STATUS_ORDER = ['Blocked', 'In Progress', 'Not Started', 'Completed'];

const Tasks: React.FC<TasksProps> = ({ tasks }) => {
  if (tasks.length === 0) {
    return (
      <div className="text-center py-16 text-base-content/50">
        <ListTodo size={48} className="mx-auto mb-3 opacity-40" />
        <p className="text-lg font-medium">No tasks yet</p>
        <p className="text-sm mt-1">Add tasks in Airtable to track them here</p>
      </div>
    );
  }

  const grouped: Record<string, TaskRecord[]> = {};
  for (const status of STATUS_ORDER) {
    grouped[status] = [];
  }
  for (const t of tasks) {
    const status = t.status || 'Not Started';
    if (!grouped[status]) grouped[status] = [];
    grouped[status].push(t);
  }

  // Sort tasks within each group by priority (Critical > High > Medium > Low)
  const priorityOrder: Record<string, number> = { Critical: 0, High: 1, Medium: 2, Low: 3 };
  for (const arr of Object.values(grouped)) {
    arr.sort((a, b) => (priorityOrder[a.priority] ?? 4) - (priorityOrder[b.priority] ?? 4));
  }

  const statusEntries = STATUS_ORDER
    .filter((s) => grouped[s] && grouped[s].length > 0)
    .map((s) => [s, grouped[s]] as const);

  return (
    <div className="space-y-4">
      {/* Summary */}
      <div className="flex items-center gap-4 text-sm text-base-content/60">
        <span>{tasks.length} total tasks</span>
        <span>·</span>
        <span>{tasks.filter((t) => t.status === 'Completed').length} completed</span>
        <span>·</span>
        <span>{tasks.filter((t) => t.status === 'Blocked').length} blocked</span>
      </div>

      {statusEntries.map(([status, statusTasks]) => {
        const config = STATUS_CONFIG[status] || STATUS_CONFIG['Not Started'];
        return (
          <div key={status} className="card bg-base-200 shadow-sm">
            <div className="card-body p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold text-sm flex items-center gap-2">
                  {config.icon}
                  {config.label}
                </h3>
                <span className="badge badge-sm badge-ghost">{statusTasks.length}</span>
              </div>
              <div className="space-y-2">
                {statusTasks.map((t) => {
                  const days = daysUntil(t.dueDate);
                  const overdue = days !== null && days < 0;
                  return (
                    <div key={t.id} className="flex items-center gap-3 p-3 bg-base-300 rounded-lg">
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-sm">{t.taskName || 'Untitled Task'}</div>
                        {t.description && (
                          <div className="text-xs text-base-content/50 mt-0.5 truncate">{t.description}</div>
                        )}
                      </div>
                      <div className="flex items-center gap-2 flex-shrink-0">
                        {t.priority && (
                          <span className={`badge badge-xs ${priorityBadge(t.priority)}`}>{t.priority}</span>
                        )}
                        {t.dueDate && (
                          <span className={`flex items-center gap-1 text-xs ${overdue ? 'text-error font-bold' : 'text-base-content/60'}`}>
                            <Calendar size={10} />
                            {formatDate(t.dueDate)}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default Tasks;
