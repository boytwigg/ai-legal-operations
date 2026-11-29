import React from 'react';
import { Briefcase, Scale, Clock, CheckSquare, DollarSign, AlertTriangle, Calendar } from 'lucide-react';
import type { DashboardData } from '../types';

interface OverviewProps {
  data: DashboardData;
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(amount);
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

const Overview: React.FC<OverviewProps> = ({ data }) => {
  const totalCases = data.cases.length;
  const activeCases = data.cases.filter((c) => c.caseStage !== 'Closed').length;

  const now = new Date();
  const upcomingDeadlines = data.deadlines
    .filter((d) => d.deadlineDate && new Date(d.deadlineDate) >= now && d.status !== 'Completed' && d.status !== 'Cancelled')
    .sort((a, b) => new Date(a.deadlineDate!).getTime() - new Date(b.deadlineDate!).getTime());

  const overdueDeadlines = data.deadlines.filter((d) => d.status === 'Overdue' || d.status === 'Urgent').length;
  const approachingDeadlines = upcomingDeadlines.length;

  const openTasks = data.tasks.filter((t) => t.status !== 'Completed').length;

  const outstandingRevenue = data.invoices
    .filter((inv) => inv.status !== 'Paid' && inv.status !== 'Void' && inv.status !== 'Written Off')
    .reduce((sum, inv) => sum + (inv.amountDue - inv.amountPaid), 0);

  const recentCases = [...data.cases]
    .filter((c) => c.dateOpened)
    .sort((a, b) => new Date(b.dateOpened!).getTime() - new Date(a.dateOpened!).getTime())
    .slice(0, 5);

  const nextDeadlines = upcomingDeadlines.slice(0, 5);

  const caseTypeBadgeClass = (type: string): string => {
    switch (type) {
      case 'Probate': return 'badge-primary';
      case 'Family Law': return 'badge-secondary';
      case 'Estate Administration': return 'badge-accent';
      case 'Guardianship': return 'badge-info';
      default: return 'badge-ghost';
    }
  };

  const deadlineStatusBadge = (status: string): string => {
    switch (status) {
      case 'Overdue': return 'badge-error';
      case 'Urgent': return 'badge-warning';
      case 'Approaching': return 'badge-info';
      default: return 'badge-ghost';
    }
  };

  return (
    <div className="space-y-6">
      {/* Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-base-content/60">
              <Briefcase size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Total Cases</span>
            </div>
            <div className="text-3xl font-bold mt-1">{totalCases}</div>
            <div className="text-xs text-base-content/50">All time</div>
          </div>
        </div>

        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-primary">
              <Scale size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Active Cases</span>
            </div>
            <div className="text-3xl font-bold mt-1">{activeCases}</div>
            <div className="text-xs text-base-content/50">Not closed</div>
          </div>
        </div>

        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-warning">
              <AlertTriangle size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Deadlines</span>
            </div>
            <div className="text-3xl font-bold mt-1">{approachingDeadlines}</div>
            <div className="text-xs text-base-content/50">
              {overdueDeadlines > 0 ? `${overdueDeadlines} overdue` : 'Upcoming'}
            </div>
          </div>
        </div>

        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-info">
              <CheckSquare size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Open Tasks</span>
            </div>
            <div className="text-3xl font-bold mt-1">{openTasks}</div>
            <div className="text-xs text-base-content/50">Not completed</div>
          </div>
        </div>

        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-success">
              <DollarSign size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Outstanding</span>
            </div>
            <div className="text-3xl font-bold mt-1">{formatCurrency(outstandingRevenue)}</div>
            <div className="text-xs text-base-content/50">Revenue due</div>
          </div>
        </div>
      </div>

      {/* Two column section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Upcoming Deadlines */}
        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <h3 className="card-title text-sm flex items-center gap-2">
              <Clock size={16} className="text-warning" />
              Upcoming Deadlines
            </h3>
            {nextDeadlines.length === 0 ? (
              <div className="text-center py-6 text-base-content/50">
                <Clock size={32} className="mx-auto mb-2 opacity-40" />
                <p className="text-sm">No upcoming deadlines</p>
                <p className="text-xs mt-1">Add deadlines in Airtable to track them here</p>
              </div>
            ) : (
              <div className="space-y-2 mt-2">
                {nextDeadlines.map((d) => {
                  const days = daysUntil(d.deadlineDate);
                  return (
                    <div key={d.id} className="flex items-center justify-between p-2 bg-base-300 rounded-lg">
                      <div className="min-w-0 flex-1">
                        <div className="font-medium text-sm truncate">{d.deadlineName || 'Untitled'}</div>
                        <div className="flex items-center gap-2 mt-0.5">
                          <span className="text-xs text-base-content/60">{formatDate(d.deadlineDate)}</span>
                          {d.deadlineType && (
                            <span className="badge badge-xs badge-outline">{d.deadlineType}</span>
                          )}
                        </div>
                      </div>
                      <div className="flex items-center gap-2 ml-2">
                        {d.status && (
                          <span className={`badge badge-xs ${deadlineStatusBadge(d.status)}`}>{d.status}</span>
                        )}
                        {days !== null && (
                          <span className={`text-xs font-mono ${days <= 3 ? 'text-error font-bold' : days <= 7 ? 'text-warning' : 'text-base-content/60'}`}>
                            {days === 0 ? 'Today' : days === 1 ? '1d' : `${days}d`}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Recent Cases */}
        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <h3 className="card-title text-sm flex items-center gap-2">
              <Calendar size={16} className="text-primary" />
              Recent Cases
            </h3>
            {recentCases.length === 0 ? (
              <div className="text-center py-6 text-base-content/50">
                <Briefcase size={32} className="mx-auto mb-2 opacity-40" />
                <p className="text-sm">No cases yet</p>
              </div>
            ) : (
              <div className="space-y-2 mt-2">
                {recentCases.map((c) => (
                  <div key={c.id} className="flex items-center justify-between p-2 bg-base-300 rounded-lg">
                    <div className="min-w-0 flex-1">
                      <div className="font-medium text-sm truncate">{c.caseName || 'Untitled'}</div>
                      <div className="flex items-center gap-2 mt-0.5">
                        <span className="text-xs text-base-content/60">{c.clientName || '—'}</span>
                        {c.caseType && (
                          <span className={`badge badge-xs ${caseTypeBadgeClass(c.caseType)}`}>{c.caseType}</span>
                        )}
                      </div>
                    </div>
                    <div className="text-right ml-2">
                      <span className="badge badge-xs badge-outline">{c.caseStage || '—'}</span>
                      <div className="text-xs text-base-content/50 mt-0.5">{formatDate(c.dateOpened)}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Overview;
