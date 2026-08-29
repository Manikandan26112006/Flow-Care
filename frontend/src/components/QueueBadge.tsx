import React from 'react';

interface StageBadgeProps {
  stage: string;
}

export const StageBadge: React.FC<StageBadgeProps> = ({ stage }) => {
  const getStyle = (s: string) => {
    switch (s) {
      case 'CHECKED_IN':
      case 'ARRIVED':
        return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'WAITING_DOCTOR':
        return 'bg-teal-50 text-teal-700 border-teal-200';
      case 'IN_DOCTOR_CONSULT':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200 font-bold';
      case 'WAITING_LAB':
      case 'IN_LAB':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      case 'WAITING_BILLING':
        return 'bg-purple-50 text-purple-700 border-purple-200';
      case 'WAITING_PHARMACY':
        return 'bg-indigo-50 text-indigo-700 border-indigo-200';
      case 'COMPLETED':
        return 'bg-slate-100 text-slate-600 border-slate-200';
      default:
        return 'bg-slate-100 text-slate-600 border-slate-200';
    }
  };

  const getLabel = (s: string) => {
    return s.replace(/_/g, ' ');
  };

  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-bold border ${getStyle(stage)} uppercase tracking-wider`}>
      {getLabel(stage)}
    </span>
  );
};

interface TriageBadgeProps {
  priority: number;
  reason?: string;
}

export const TriageBadge: React.FC<TriageBadgeProps> = ({ priority, reason }) => {
  const getStyle = (p: number) => {
    switch (p) {
      case 1:
        return 'bg-red-100 text-red-700 border-red-300 animate-pulse';
      case 2:
        return 'bg-orange-100 text-orange-700 border-orange-300';
      case 3:
        return 'bg-amber-100 text-amber-700 border-amber-300';
      case 4:
        return 'bg-emerald-100 text-emerald-700 border-emerald-300';
      default:
        return 'bg-slate-100 text-slate-600 border-slate-200';
    }
  };

  const labels: Record<number, string> = {
    1: '1 - EMERGENCY',
    2: '2 - URGENT',
    3: '3 - MEDIUM',
    4: '4 - ROUTINE'
  };

  return (
    <span 
      className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-bold border ${getStyle(priority)}`}
      title={reason || 'Triage priority score'}
    >
      {labels[priority] || `P-${priority}`}
    </span>
  );
};
