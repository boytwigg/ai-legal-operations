import React, { useState } from 'react';
import { Search, Briefcase, User, Calendar } from 'lucide-react';
import type { CaseRecord } from '../types';

interface CasePipelineProps {
  cases: CaseRecord[];
}

const STAGE_ORDER = [
  'Intake',
  'Filed',
  'Summons Issued',
  'Served',
  'At Issue',
  'Discovery',
  'Mediation',
  'Trial Preparation',
  'Closed',
];

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

const caseTypeBadgeClass = (type: string): string => {
  switch (type) {
    case 'Probate': return 'badge-primary';
    case 'Family Law': return 'badge-secondary';
    case 'Estate Administration': return 'badge-accent';
    case 'Guardianship': return 'badge-info';
    default: return 'badge-ghost';
  }
};

const stageColorClass = (stage: string): string => {
  switch (stage) {
    case 'Intake': return 'border-l-info';
    case 'Filed': return 'border-l-primary';
    case 'Summons Issued': return 'border-l-secondary';
    case 'Served': return 'border-l-accent';
    case 'At Issue': return 'border-l-warning';
    case 'Discovery': return 'border-l-success';
    case 'Mediation': return 'border-l-info';
    case 'Trial Preparation': return 'border-l-error';
    case 'Closed': return 'border-l-base-content/30';
    default: return 'border-l-base-content/20';
  }
};

const CasePipeline: React.FC<CasePipelineProps> = ({ cases }) => {
  const [search, setSearch] = useState('');
  const [filterType, setFilterType] = useState<string>('All');

  const caseTypes = ['All', ...Array.from(new Set(cases.map((c) => c.caseType).filter(Boolean)))];

  const filtered = cases.filter((c) => {
    const matchesSearch =
      !search ||
      c.caseName.toLowerCase().includes(search.toLowerCase()) ||
      c.clientName.toLowerCase().includes(search.toLowerCase()) ||
      c.courtCaseNumber.toLowerCase().includes(search.toLowerCase());
    const matchesType = filterType === 'All' || c.caseType === filterType;
    return matchesSearch && matchesType;
  });

  // Group by stage
  const grouped: Record<string, CaseRecord[]> = {};
  for (const stage of STAGE_ORDER) {
    grouped[stage] = [];
  }
  for (const c of filtered) {
    const stage = c.caseStage || 'Intake';
    if (!grouped[stage]) grouped[stage] = [];
    grouped[stage].push(c);
  }
  // Add any stages not in STAGE_ORDER
  for (const c of filtered) {
    if (!STAGE_ORDER.includes(c.caseStage) && c.caseStage) {
      if (!grouped[c.caseStage]) grouped[c.caseStage] = [];
    }
  }

  const stagesWithCases = Object.entries(grouped).filter(([_, arr]) => arr.length > 0);

  return (
    <div className="space-y-4">
      {/* Search and Filter */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-base-content/40" />
          <input
            type="text"
            placeholder="Search cases by name, client, or case number..."
            className="input input-bordered w-full pl-10 input-sm"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          className="select select-bordered select-sm w-full sm:w-48"
          value={filterType}
          onChange={(e) => setFilterType(e.target.value)}
        >
          {caseTypes.map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
      </div>

      <div className="text-sm text-base-content/60">
        Showing {filtered.length} of {cases.length} cases
      </div>

      {/* Pipeline */}
      {stagesWithCases.length === 0 ? (
        <div className="text-center py-12 text-base-content/50">
          <Briefcase size={40} className="mx-auto mb-3 opacity-40" />
          <p className="text-lg font-medium">No cases found</p>
          <p className="text-sm mt-1">Try adjusting your search or filters</p>
        </div>
      ) : (
        <div className="space-y-4">
          {stagesWithCases.map(([stage, stageCases]) => (
            <div key={stage} className="card bg-base-200 shadow-sm">
              <div className="card-body p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-semibold text-sm flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${stage === 'Intake' ? 'bg-info' : stage === 'Closed' ? 'bg-base-content/30' : 'bg-primary'}`} />
                    {stage}
                  </h3>
                  <span className="badge badge-sm badge-ghost">{stageCases.length}</span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
                  {stageCases.map((c) => (
                    <div
                      key={c.id}
                      className={`p-3 bg-base-300 rounded-lg border-l-4 ${stageColorClass(stage)}`}
                    >
                      <div className="font-medium text-sm truncate">{c.caseName || 'Untitled Case'}</div>
                      {c.clientName && (
                        <div className="flex items-center gap-1 mt-1 text-xs text-base-content/60">
                          <User size={12} />
                          <span className="truncate">{c.clientName}</span>
                        </div>
                      )}
                      <div className="flex items-center justify-between mt-2">
                        {c.caseType && (
                          <span className={`badge badge-xs ${caseTypeBadgeClass(c.caseType)}`}>
                            {c.caseType}
                          </span>
                        )}
                        {c.dateOpened && (
                          <span className="flex items-center gap-1 text-xs text-base-content/50">
                            <Calendar size={10} />
                            {formatDate(c.dateOpened)}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default CasePipeline;
