import React, { useState } from 'react';
import { api } from '../services/api';
import { Siren, X, AlertTriangle, CheckCircle2 } from 'lucide-react';
import type { Department } from '../types';

interface EmergencyAlertModalProps {
  isOpen: boolean;
  onClose: () => void;
  departments: Department[];
  broadcastData?: {
    title?: string;
    token_id?: string;
    patient_name?: string;
    location?: string;
    triage_reason?: string;
    message?: string;
  } | null;
}

export const EmergencyAlertModal: React.FC<EmergencyAlertModalProps> = ({
  isOpen,
  onClose,
  departments,
  broadcastData
}) => {
  const [patientName, setPatientName] = useState('');
  const [age, setAge] = useState<number>(45);
  const [phone, setPhone] = useState('+1 (555) 911-0000');
  const [deptId, setDeptId] = useState<number>(departments[0]?.id || 1);
  const [reason, setReason] = useState('Acute chest pain & severe trauma');
  const [loading, setLoading] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.triggerEmergency({
        patient_name: patientName || 'Emergency Unidentified Patient',
        age: Number(age),
        phone: phone || '+1 (555) 911-0000',
        department_id: Number(deptId),
        triage_reason: reason
      });
      setSuccessMsg(`Emergency patient ${res.token_id} created! Priority #1 Override Broadcasted.`);
      setTimeout(() => {
        setSuccessMsg('');
        onClose();
      }, 2500);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/70 backdrop-blur-sm">
      <div className="bg-white w-full max-w-lg rounded-3xl p-6 border-2 border-red-500 shadow-2xl relative animate-in fade-in zoom-in duration-150">
        
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-slate-700 p-2 rounded-full hover:bg-slate-100 transition"
        >
          <X className="w-5 h-5" />
        </button>

        {/* Display Incoming Broadcast Alert */}
        {broadcastData ? (
          <div className="space-y-4 text-center">
            <div className="inline-flex p-4 rounded-2xl bg-red-100 text-red-600 border border-red-200 animate-bounce">
              <Siren className="w-12 h-12" />
            </div>
            <div>
              <h2 className="text-2xl font-black text-red-600 tracking-wide">{broadcastData.title || '🚨 EMERGENCY BROADCAST'}</h2>
              <p className="text-sm text-slate-600 mt-1 font-medium">{broadcastData.message}</p>
            </div>

            <div className="bg-red-50 border border-red-200 p-4 rounded-2xl text-left space-y-2 text-xs font-medium">
              <div className="flex justify-between">
                <span className="text-slate-500">Emergency Token:</span>
                <span className="font-mono font-bold text-red-700 text-base">{broadcastData.token_id}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Patient Name:</span>
                <span className="font-bold text-slate-900">{broadcastData.patient_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Target Location:</span>
                <span className="font-bold text-blue-700">{broadcastData.location}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Triage Reason:</span>
                <span className="font-bold text-amber-700">{broadcastData.triage_reason}</span>
              </div>
            </div>

            <button
              onClick={onClose}
              className="w-full bg-red-600 hover:bg-red-700 text-white font-bold py-3 rounded-xl shadow-md transition"
            >
              Acknowledge & Clear Alert
            </button>
          </div>
        ) : (
          /* Emergency Trigger Form */
          <div>
            <div className="flex items-center space-x-3 mb-4">
              <div className="p-3 bg-red-100 text-red-600 rounded-xl border border-red-200">
                <AlertTriangle className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-slate-900">Trigger Emergency Red Alert</h3>
                <p className="text-xs text-red-600 font-medium">Overrides queue order & bumps patient to Priority 1</p>
              </div>
            </div>

            {successMsg ? (
              <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl flex items-center space-x-3 text-sm font-semibold">
                <CheckCircle2 className="w-6 h-6 flex-shrink-0 text-emerald-600" />
                <span>{successMsg}</span>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-4 text-xs font-medium">
                <div>
                  <label className="block text-slate-700 mb-1">Patient Full Name</label>
                  <input
                    type="text"
                    required
                    value={patientName}
                    onChange={(e) => setPatientName(e.target.value)}
                    placeholder="e.g. John Doe (or Trauma Patient)"
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-red-500"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-slate-700 mb-1">Age</label>
                    <input
                      type="number"
                      required
                      value={age}
                      onChange={(e) => setAge(Number(e.target.value))}
                      className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-red-500"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-700 mb-1">Contact Phone</label>
                    <input
                      type="text"
                      required
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-red-500"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-slate-700 mb-1">Assigned Department</label>
                  <select
                    value={deptId}
                    onChange={(e) => setDeptId(Number(e.target.value))}
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-red-500"
                  >
                    {departments.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name} ({d.location})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-slate-700 mb-1">Emergency Triage Reason</label>
                  <textarea
                    rows={2}
                    required
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-red-500"
                  />
                </div>

                <div className="pt-2 flex items-center justify-end space-x-3">
                  <button
                    type="button"
                    onClick={onClose}
                    className="px-4 py-2.5 bg-slate-100 text-slate-700 font-bold rounded-xl hover:bg-slate-200 transition"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={loading}
                    className="px-5 py-2.5 bg-red-600 hover:bg-red-700 text-white font-bold rounded-xl shadow-md transition border border-red-700"
                  >
                    {loading ? 'Broadcasting...' : 'Broadcast Emergency Red Alert'}
                  </button>
                </div>
              </form>
            )}

          </div>
        )}

      </div>
    </div>
  );
};
