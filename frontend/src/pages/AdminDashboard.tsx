import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { AnalyticsOverview, LabRecommendation, Patient } from '../types';
import { MetricCard } from '../components/MetricCard';
import { StageBadge, TriageBadge } from '../components/QueueBadge';
import { 
  Users, 
  Clock, 
  Sparkles, 
  TrendingUp, 
  ArrowRightLeft, 
  RefreshCw,
  Building2,
  CheckCircle,
  Siren,
  HelpCircle,
  X,
  Activity
} from 'lucide-react';
import { 
  ResponsiveContainer, 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  Tooltip, 
  BarChart, 
  Bar, 
  Cell 
} from 'recharts';

export const AdminDashboard: React.FC = () => {
  const [analytics, setAnalytics] = useState<AnalyticsOverview | null>(null);
  const [recommendations, setRecommendations] = useState<LabRecommendation[]>([]);
  const [hourlyTrends, setHourlyTrends] = useState<any[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [showWhyModal, setShowWhyModal] = useState<LabRecommendation | null>(null);

  const fetchData = async () => {
    try {
      const [anData, recData, trendData, patData] = await Promise.all([
        api.getAnalytics(),
        api.getRecommendations(),
        api.getHourlyTrends(),
        api.listPatients()
      ]);
      setAnalytics(anData);
      setRecommendations(recData);
      setHourlyTrends(trendData);
      setPatients(patData);
    } catch (err) {
      console.error('Failed to load admin dashboard data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const timer = setInterval(fetchData, 8000);
    return () => clearInterval(timer);
  }, []);

  const handleExecuteReroute = async (rec: LabRecommendation) => {
    try {
      await api.rerouteLab({
        patient_id: rec.patient_id,
        target_lab_id: rec.target_lab_id,
        reason: rec.reason
      });
      setActionMsg(`AI Action Executed: Transferred ${rec.patient_name} to ${rec.target_lab_name}. Saved ~${rec.wait_savings_mins} mins.`);
      fetchData();
      setTimeout(() => setActionMsg(null), 4000);
    } catch (err) {
      console.error(err);
    }
  };

  if (loading && !analytics) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex items-center space-x-3 text-blue-600 font-semibold text-sm">
          <RefreshCw className="w-5 h-5 animate-spin" />
          <span>Loading Operational Command Center...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12">
      
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight">Admin Operational Command Center</h2>
          <p className="text-xs text-slate-500 mt-0.5">Live hospital monitoring, queue metrics, bottleneck predictions & AI flow optimization</p>
        </div>
        <button
          onClick={fetchData}
          className="flex items-center space-x-2 bg-white hover:bg-slate-100 text-slate-700 text-xs font-bold px-3.5 py-2 rounded-xl border border-slate-300 transition shadow-sm self-start"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Sync Live Data</span>
        </button>
      </div>

      {actionMsg && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl flex items-center space-x-3 text-xs font-semibold shadow-sm animate-in fade-in">
          <CheckCircle className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{actionMsg}</span>
        </div>
      )}

      {/* Top Operational Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Patients Inside"
          value={analytics?.patients_inside || 12}
          subtitle={`Total today: ${analytics?.total_patients_today || 25}`}
          icon={<Users className="w-5 h-5 text-blue-600" />}
          badgeBg="bg-blue-50 border-blue-200"
          trend="Active in hospital facility"
        />
        <MetricCard
          title="Waiting Patients"
          value={analytics?.waiting_patients || 8}
          subtitle="Pending OPD / Lab"
          icon={<Clock className="w-5 h-5 text-teal-600" />}
          badgeBg="bg-teal-50 border-teal-200"
          trend="In queue across counters"
        />
        <MetricCard
          title="Currently Serving"
          value={analytics?.currently_serving_count || 4}
          subtitle="Doctor & Lab rooms"
          icon={<Activity className="w-5 h-5 text-emerald-600" />}
          badgeBg="bg-emerald-50 border-emerald-200"
          trend="Active consultation / test"
        />
        <MetricCard
          title="Emergency Cases"
          value={analytics?.emergency_cases_count || 1}
          subtitle="Priority 1 Red Alert"
          icon={<Siren className="w-5 h-5 text-red-600" />}
          badgeBg="bg-red-50 border-red-200"
          trend="Queue priority #1"
        />
      </div>

      {/* Department Queue Cards Grid */}
      <div className="space-y-3">
        <h3 className="text-sm font-extrabold text-slate-900 uppercase tracking-wider">Department Queue Status Cards</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {(analytics?.department_stats || []).filter(d => ['General Medicine','Cardiology'].includes(d.dept_name)).map((d) => (
            <div key={d.dept_id} className="clean-card p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-900 text-xs truncate">{d.dept_name.split(' ')[0]}</span>
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                  d.congestion_risk === 'HIGH' || d.congestion_risk === 'CRITICAL' 
                    ? 'bg-amber-100 text-amber-800 border-amber-300' 
                    : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                }`}>
                  {d.congestion_risk}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                <div>
                  <span className="text-[10px] text-slate-500 font-medium">Queue</span>
                  <p className="text-base font-extrabold text-slate-900">{d.active_queue_count}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-500 font-medium">Avg Wait</span>
                  <p className="text-base font-extrabold text-blue-600">{d.avg_wait_mins}m</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-500 font-medium">Capacity</span>
                  <p className="text-xs font-semibold text-slate-700">{d.total_capacity}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-500 font-medium">Utilization</span>
                  <p className="text-xs font-semibold text-slate-900">{d.utilization_pct || 45}%</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Waiting Time UI & Bottleneck Prediction Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Waiting Time UI Card */}
        <div className="clean-card p-6 space-y-4">
          <div className="flex items-center space-x-3 border-b border-slate-100 pb-3">
            <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl border border-blue-100">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900">Hospital Waiting Time Analysis</h3>
              <p className="text-xs text-slate-500">Live wait vs Scikit-Learn predicted model forecast</p>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="bg-slate-50 p-3 rounded-2xl border border-slate-200">
              <span className="text-[10px] font-bold text-slate-500 uppercase">Current</span>
              <p className="text-xl font-black text-slate-900 mt-0.5">{analytics?.current_wait_mins || 24} min</p>
            </div>
            <div className="bg-slate-50 p-3 rounded-2xl border border-slate-200">
              <span className="text-[10px] font-bold text-slate-500 uppercase">Predicted</span>
              <p className="text-xl font-black text-blue-600 mt-0.5">{analytics?.predicted_wait_mins || 38} min</p>
            </div>
            <div className="bg-amber-50 p-3 rounded-2xl border border-amber-200">
              <span className="text-[10px] font-bold text-amber-700 uppercase">Risk Trend</span>
              <p className="text-xl font-black text-amber-700 mt-0.5">{analytics?.wait_trend_risk || 'HIGH'}</p>
            </div>
          </div>

          <p className="text-xs text-slate-500 font-medium">
            Predictive model forecasts queue peak in ~25 minutes based on historical arrival rate.
          </p>
        </div>

        {/* Lab analytics removed for minimal prototype */}

        {/* AI Recommendation Card with WHY button */}
        <div className="clean-card p-6 bg-gradient-to-br from-teal-500/10 via-white to-blue-50 border-2 border-teal-400 space-y-4 shadow-sm">
          <div className="flex items-center space-x-2 text-teal-700 font-bold text-xs">
            <Sparkles className="w-5 h-5 text-teal-600 animate-pulse" />
            <span className="uppercase tracking-wider">AI RECOMMENDED ACTION</span>
          </div>

          {recommendations.length > 0 ? (
            <div className="space-y-3">
              <h4 className="text-base font-extrabold text-slate-900">"{recommendations[0].reason}"</h4>
              
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="bg-white p-3 rounded-xl border border-slate-200">
                  <span className="font-bold text-slate-800">Lab A (Pathology):</span>
                  <p className="text-slate-600 font-medium">18 waiting (~32 min)</p>
                </div>
                <div className="bg-white p-3 rounded-xl border border-teal-200">
                  <span className="font-bold text-teal-700">Lab B (Radiology):</span>
                  <p className="text-teal-600 font-medium">6 waiting (~11 min)</p>
                </div>
              </div>

              <div className="flex items-center space-x-2 pt-2">
                <button
                  onClick={() => setShowWhyModal(recommendations[0])}
                  className="flex-1 flex items-center justify-center space-x-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-bold py-2.5 rounded-xl border border-slate-300 transition"
                >
                  <HelpCircle className="w-4 h-4 text-blue-600" />
                  <span>Why?</span>
                </button>

                <button
                  onClick={() => handleExecuteReroute(recommendations[0])}
                  className="flex-1 flex items-center justify-center space-x-1.5 bg-teal-600 hover:bg-teal-700 text-white text-xs font-bold py-2.5 rounded-xl shadow-sm transition"
                >
                  <ArrowRightLeft className="w-4 h-4" />
                  <span>Execute Reroute</span>
                </button>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-4 text-center">All hospital section queues are currently balanced.</p>
          )}
        </div>

      </div>

      {/* Recharts Analytics Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        <div className="clean-card p-5">
          <h3 className="text-sm font-bold text-slate-900 flex items-center space-x-2 mb-3">
            <TrendingUp className="w-4 h-4 text-blue-600" />
            <span>24-Hour Patient Queue vs ML Predicted Load</span>
          </h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={hourlyTrends}>
                <defs>
                  <linearGradient id="colorActual" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#2563eb" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="#2563eb" stopOpacity={0}/>
                  </linearGradient>
                  <linearGradient id="colorPredict" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0d9488" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="#0d9488" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <XAxis dataKey="time" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#cbd5e1', borderRadius: '12px', fontSize: '12px' }} />
                <Area type="monotone" dataKey="actual_patients" stroke="#2563eb" strokeWidth={2} fillOpacity={1} fill="url(#colorActual)" name="Actual Patients" />
                <Area type="monotone" dataKey="ml_predicted_queue" stroke="#0d9488" strokeDasharray="3 3" strokeWidth={2} fillOpacity={1} fill="url(#colorPredict)" name="ML Predicted Load" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="clean-card p-5">
          <h3 className="text-sm font-bold text-slate-900 flex items-center space-x-2 mb-3">
            <Building2 className="w-4 h-4 text-teal-600" />
            <span>Department Utilization & Queue Bar Chart</span>
          </h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.department_stats || []}>
                <XAxis dataKey="dept_name" stroke="#64748b" fontSize={10} tickFormatter={(val) => val.split(' ')[0]} />
                <YAxis stroke="#64748b" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#cbd5e1', borderRadius: '12px', fontSize: '12px' }} />
                <Bar dataKey="active_queue_count" name="Active Queue Count" radius={[6, 6, 0, 0]}>
                  {(analytics?.department_stats || []).map((entry, index) => {
                    const color = entry.congestion_risk === 'HIGH' || entry.congestion_risk === 'CRITICAL' ? '#ea580c' : '#2563eb';
                    return <Cell key={`cell-${index}`} fill={color} />;
                  })}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>

      {/* Patients Table */}
      <div className="clean-card p-5">
        <h3 className="text-base font-bold text-slate-900 mb-3">Live Active Patients Monitor</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-medium">
            <thead className="bg-slate-50 text-slate-500 uppercase font-bold border-b border-slate-200">
              <tr>
                <th className="p-3">Token</th>
                <th className="p-3">Patient Name</th>
                <th className="p-3">Department</th>
                <th className="p-3">Stage</th>
                <th className="p-3">Triage</th>
                <th className="p-3">Est. Wait</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {patients.slice(0, 8).map((p) => (
                <tr key={p.id} className="hover:bg-slate-50 transition">
                  <td className="p-3 font-mono font-bold text-blue-700">{p.token_id}</td>
                  <td className="p-3 font-bold text-slate-900">{p.full_name}</td>
                  <td className="p-3 text-slate-600">{p.current_department_name || 'General'}</td>
                  <td className="p-3"><StageBadge stage={p.stage} /></td>
                  <td className="p-3"><TriageBadge priority={p.triage_priority} /></td>
                  <td className="p-3 font-bold text-slate-700">{p.estimated_wait_mins} min</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* WHY Modal */}
      {showWhyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm">
          <div className="bg-white w-full max-w-md rounded-3xl p-6 border border-slate-200 shadow-2xl relative animate-in fade-in zoom-in duration-150">
            <button
              onClick={() => setShowWhyModal(null)}
              className="absolute top-4 right-4 text-slate-400 hover:text-slate-700 p-2 rounded-full hover:bg-slate-100 transition"
            >
              <X className="w-5 h-5" />
            </button>

            <div className="flex items-center space-x-3 mb-4">
              <div className="p-3 bg-teal-50 text-teal-600 rounded-2xl border border-teal-100">
                <HelpCircle className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900">Why was this recommendation generated?</h3>
                <p className="text-xs text-slate-500">AI Machine Learning Flow Explanation</p>
              </div>
            </div>

            <div className="bg-slate-50 border border-slate-200 p-4 rounded-2xl space-y-3 text-xs font-medium text-slate-700">
              <p className="leading-relaxed">
                {showWhyModal.why_explanation}
              </p>
              <div className="pt-2 border-t border-slate-200 flex justify-between font-bold text-slate-900">
                <span>Predicted Wait Time Reduction:</span>
                <span className="text-teal-600">~{showWhyModal.wait_savings_mins} Minutes Saved</span>
              </div>
            </div>

            <button
              onClick={() => setShowWhyModal(null)}
              className="mt-5 w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 rounded-xl text-xs shadow-sm transition"
            >
              Understood
            </button>
          </div>
        </div>
      )}

    </div>
  );
};
