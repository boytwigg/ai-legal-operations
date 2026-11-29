import React, { useState, useEffect, useCallback } from 'react';
import { createRoot } from 'react-dom/client';
import { Home, Briefcase, Clock, CheckSquare, DollarSign, RefreshCw, AlertCircle } from 'lucide-react';
import type { DashboardData, TabId } from './types';
import { fetchAllData } from './utils/airtable';
import Overview from './components/Overview';
import CasePipeline from './components/CasePipeline';
import Deadlines from './components/Deadlines';
import Tasks from './components/Tasks';
import Billing from './components/Billing';

const TABS: { id: TabId; label: string; icon: React.ReactNode }[] = [
  { id: 'overview', label: 'Overview', icon: <Home size={16} /> },
  { id: 'cases', label: 'Cases', icon: <Briefcase size={16} /> },
  { id: 'deadlines', label: 'Deadlines', icon: <Clock size={16} /> },
  { id: 'tasks', label: 'Tasks', icon: <CheckSquare size={16} /> },
  { id: 'billing', label: 'Billing', icon: <DollarSign size={16} /> },
];

function App() {
  const [activeTab, setActiveTab] = useState<TabId>('overview');
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async (isRefresh = false) => {
    try {
      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }
      setError(null);
      const result = await fetchAllData();
      setData(result);
    } catch (err) {
      console.error('Failed to load data:', err);
      setError(err instanceof Error ? err.message : 'Failed to load data from Airtable');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-screen gap-3">
        <span className="loading loading-spinner loading-lg text-primary" />
        <p className="text-sm text-base-content/60">Loading practice data...</p>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="flex flex-col items-center justify-center h-screen gap-3 p-6">
        <AlertCircle size={48} className="text-error" />
        <p className="text-lg font-medium">Failed to Load Dashboard</p>
        <p className="text-sm text-base-content/60 text-center max-w-md">{error}</p>
        <button className="btn btn-primary btn-sm mt-2" onClick={() => loadData()}>
          Try Again
        </button>
      </div>
    );
  }

  if (!data) return null;

  return (
    <div className="min-h-screen flex flex-col">
      {/* Tab Bar */}
      <div className="sticky top-0 z-10 bg-base-100 border-b border-base-300">
        <div className="flex items-center justify-between px-4">
          <div role="tablist" className="tabs tabs-bordered flex-1">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                role="tab"
                className={`tab gap-2 ${activeTab === tab.id ? 'tab-active font-semibold' : ''}`}
                onClick={() => setActiveTab(tab.id)}
              >
                {tab.icon}
                <span className="hidden sm:inline">{tab.label}</span>
              </button>
            ))}
          </div>
          <button
            className={`btn btn-ghost btn-sm ml-2 ${refreshing ? 'loading' : ''}`}
            onClick={() => loadData(true)}
            disabled={refreshing}
            title="Refresh data"
          >
            <RefreshCw size={16} className={refreshing ? 'animate-spin' : ''} />
          </button>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="alert alert-warning mx-4 mt-3">
          <AlertCircle size={16} />
          <span className="text-sm">Some data may be stale: {error}</span>
        </div>
      )}

      {/* Content */}
      <div className="flex-1 p-4">
        {activeTab === 'overview' && <Overview data={data} />}
        {activeTab === 'cases' && <CasePipeline cases={data.cases} />}
        {activeTab === 'deadlines' && <Deadlines deadlines={data.deadlines} courtEvents={data.courtEvents} />}
        {activeTab === 'tasks' && <Tasks tasks={data.tasks} />}
        {activeTab === 'billing' && <Billing invoices={data.invoices} timeEntries={data.timeEntries} />}
      </div>
    </div>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
