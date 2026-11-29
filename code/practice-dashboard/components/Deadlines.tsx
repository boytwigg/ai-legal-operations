import React from 'react';
import { Clock, AlertTriangle, Calendar, MapPin, Gavel } from 'lucide-react';
import type { DeadlineRecord, CourtEventRecord } from '../types';

interface DeadlinesProps {
  deadlines: DeadlineRecord[];
  courtEvents: CourtEventRecord[];
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });
}

function formatDateTime(dateStr: string | null): string {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleString('en-US', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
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

const statusBadge = (status: string): string => {
  switch (status) {
    case 'Overdue': return 'badge-error';
    case 'Urgent': return 'badge-warning';
    case 'Approaching': return 'badge-info';
    case 'Upcoming': return 'badge-ghost';
    case 'Completed': return 'badge-success';
    case 'Cancelled': return 'badge-neutral';
    default: return 'badge-ghost';
  }
};

const typeBadge = (type: string): string => {
  switch (type) {
    case 'Court Hearing': return 'badge-error';
    case 'Filing Deadline': return 'badge-warning';
    case 'Discovery Deadline': return 'badge-info';
    case 'Statute of Limitations': return 'badge-error';
    case 'Mediation': return 'badge-accent';
    case 'Answer Due': return 'badge-secondary';
    default: return 'badge-ghost';
  }
};

const prepStatusBadge = (status: string): string => {
  switch (status) {
    case 'Ready': return 'badge-success';
    case 'In Progress': return 'badge-warning';
    case 'Not Started': return 'badge-error';
    default: return 'badge-ghost';
  }
};

const Deadlines: React.FC<DeadlinesProps> = ({ deadlines, courtEvents }) => {
  const sortedDeadlines = [...deadlines]
    .filter((d) => d.status !== 'Completed' && d.status !== 'Cancelled')
    .sort((a, b) => {
      if (!a.deadlineDate) return 1;
      if (!b.deadlineDate) return -1;
      return new Date(a.deadlineDate).getTime() - new Date(b.deadlineDate).getTime();
    });

  const completedDeadlines = deadlines.filter((d) => d.status === 'Completed' || d.status === 'Cancelled');

  const sortedEvents = [...courtEvents]
    .filter((e) => e.status !== 'Done')
    .sort((a, b) => {
      if (!a.dateTime) return 1;
      if (!b.dateTime) return -1;
      return new Date(a.dateTime).getTime() - new Date(b.dateTime).getTime();
    });

  const hasAny = sortedDeadlines.length > 0 || sortedEvents.length > 0;

  return (
    <div className="space-y-6">
      {/* Court Events */}
      <div className="card bg-base-200 shadow-sm">
        <div className="card-body p-4">
          <h3 className="card-title text-sm flex items-center gap-2">
            <Gavel size={16} className="text-error" />
            Court Events
            <span className="badge badge-sm badge-ghost">{sortedEvents.length}</span>
          </h3>

          {sortedEvents.length === 0 ? (
            <div className="text-center py-8 text-base-content/50">
              <Gavel size={36} className="mx-auto mb-2 opacity-40" />
              <p className="text-sm">No upcoming court events</p>
              <p className="text-xs mt-1">Add court events in Airtable to see them here</p>
            </div>
          ) : (
            <div className="space-y-2 mt-2">
              {sortedEvents.map((e) => {
                const days = daysUntil(e.dateTime);
                return (
                  <div key={e.id} className="flex items-center gap-3 p-3 bg-base-300 rounded-lg">
                    <div className="flex-shrink-0 flex flex-col items-center justify-center w-12 h-12 bg-base-100 rounded-lg">
                      <Calendar size={14} className="text-error" />
                      {days !== null && (
                        <span className={`text-xs font-bold ${days <= 3 ? 'text-error' : days <= 7 ? 'text-warning' : 'text-base-content/60'}`}>
                          {days === 0 ? 'Now' : days < 0 ? 'Past' : `${days}d`}
                        </span>
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-sm">{e.name || 'Untitled Event'}</div>
                      <div className="text-xs text-base-content/60 mt-0.5">{formatDateTime(e.dateTime)}</div>
                      {e.location && (
                        <div className="flex items-center gap-1 text-xs text-base-content/50 mt-0.5">
                          <MapPin size={10} />
                          {e.location}
                        </div>
                      )}
                    </div>
                    <div className="flex flex-col items-end gap-1">
                      {e.eventType && <span className="badge badge-xs badge-outline">{e.eventType}</span>}
                      {e.prepStatus && (
                        <span className={`badge badge-xs ${prepStatusBadge(e.prepStatus)}`}>{e.prepStatus}</span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Deadlines */}
      <div className="card bg-base-200 shadow-sm">
        <div className="card-body p-4">
          <h3 className="card-title text-sm flex items-center gap-2">
            <Clock size={16} className="text-warning" />
            Deadlines
            <span className="badge badge-sm badge-ghost">{sortedDeadlines.length}</span>
          </h3>

          {sortedDeadlines.length === 0 ? (
            <div className="text-center py-8 text-base-content/50">
              <Clock size={36} className="mx-auto mb-2 opacity-40" />
              <p className="text-sm">No upcoming deadlines</p>
              <p className="text-xs mt-1">Add deadlines in Airtable to see them here</p>
            </div>
          ) : (
            <div className="space-y-2 mt-2">
              {sortedDeadlines.map((d) => {
                const days = daysUntil(d.deadlineDate);
                return (
                  <div key={d.id} className="flex items-center gap-3 p-3 bg-base-300 rounded-lg">
                    <div className="flex-shrink-0 flex flex-col items-center justify-center w-12 h-12 bg-base-100 rounded-lg">
                      <AlertTriangle size={14} className={days !== null && days <= 3 ? 'text-error' : 'text-warning'} />
                      {days !== null && (
                        <span className={`text-xs font-bold ${days < 0 ? 'text-error' : days <= 3 ? 'text-error' : days <= 7 ? 'text-warning' : 'text-base-content/60'}`}>
                          {days < 0 ? `${Math.abs(days)}d ago` : days === 0 ? 'Today' : `${days}d`}
                        </span>
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-sm">{d.deadlineName || 'Untitled Deadline'}</div>
                      <div className="text-xs text-base-content/60 mt-0.5">{formatDate(d.deadlineDate)}</div>
                    </div>
                    <div className="flex flex-col items-end gap-1">
                      {d.deadlineType && (
                        <span className={`badge badge-xs ${typeBadge(d.deadlineType)}`}>{d.deadlineType}</span>
                      )}
                      {d.status && (
                        <span className={`badge badge-xs ${statusBadge(d.status)}`}>{d.status}</span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Completed deadlines summary */}
      {completedDeadlines.length > 0 && (
        <div className="text-sm text-base-content/50 text-center">
          {completedDeadlines.length} completed/cancelled deadline{completedDeadlines.length !== 1 ? 's' : ''} hidden
        </div>
      )}
    </div>
  );
};

export default Deadlines;
