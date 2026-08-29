import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { Patient, Department } from '../types';
import { StageBadge, TriageBadge } from '../components/QueueBadge';
import { 
  QrCode, 
  Search, 
  UserCheck, 
  CheckCircle2, 
  Siren, 
  Send, 
  PhoneCall,
  Plus
} from 'lucide-react';

export const AssistantDashboard: React.FC = () => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [selectedDeptId, setSelectedDeptId] = useState<number | 'ALL'>('ALL');
  const [selectedStageFilter, setSelectedStageFilter] = useState<'WAITING' | 'COMPLETED' | 'ALL'>('WAITING');
  const [tokenInput, setTokenInput] = useState('');
  const [activePatient, setActivePatient] = useState<Patient | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Prescription Form State
  const [medName, setMedName] = useState('Paracetamol 500mg');
  const [medQty, setMedQty] = useState<number>(10);
  const [prescriptionItems, setPrescriptionItems] = useState<Array<{ name: string; qty: number; price: number }>>([]);
  const [isSending, setIsSending] = useState(false);
  const diagnosisText = 'Acute fever & viral infection';

  const priceMap: Record<string, number> = {
    'Paracetamol 500mg': 6.25,
    'Amoxicillin 250mg': 14.0,
    'Ibuprofen 400mg': 8.0,
    'Vitamin C 500mg': 5.0
  };

  const fetchData = async () => {
    try {
      const [deptData] = await Promise.all([
        api.getDepartments()
      ]);
      const patData = await api.listPatients(selectedStageFilter === 'ALL' ? undefined : (selectedStageFilter === 'WAITING' ? 'CHECKED_IN' : 'COMPLETED'));
      setPatients(patData);
      setDepartments(deptData);
      
      if (!activePatient && patData.length > 0) {
        setActivePatient(patData[0]);
      } else if (activePatient) {
        const updated = patData.find(p => p.id === activePatient.id);
        if (updated) setActivePatient(updated);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchData();
    const timer = setInterval(fetchData, 5000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    fetchData();
  }, [selectedStageFilter]);

  const handleVerifyQR = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tokenInput) return;
    try {
      const p = await api.lookupPatient(tokenInput);
      setActivePatient(p);
      setNotice(`Verified Patient: Token ${p.token_id} | ${p.full_name} | Expected: ${p.expected_time_window || '4:00 PM–4:30 PM'}`);
    } catch (err) {
      alert('Token not found. Try a numeric token like 1 or 2');
    }
  };

  const handleAddMedicine = () => {
    const price = priceMap[medName] || 0;
    setPrescriptionItems((cur) => [...cur, { name: medName, qty: medQty, price }]);
    setMedQty(1);
  };

  const handleCallNext = async () => {
    const waiting = patients.find(p => p.stage === 'CHECKED_IN' || p.stage === 'WAITING_DOCTOR');
    if (waiting) {
      const updated = await api.updateStage({
        patient_id: waiting.id,
        next_stage: 'IN_DOCTOR_CONSULT'
      });
      setActivePatient(updated);
      setNotice(`Calling Token ${updated.token_id} (${updated.full_name}) to Doctor Room!`);
      fetchData();
    } else {
      setNotice('No patients currently waiting in line.');
    }
  };

  const handleUpdateStage = async (nextStage: string) => {
    if (!activePatient) return;
    try {
      setIsSending(true);
      // Build prescription JSON from prescriptionItems
      const presJson = JSON.stringify(prescriptionItems.map((it) => ({ name: it.name, qty: it.qty })));
      const totalAmount = prescriptionItems.reduce((s, it) => s + it.qty * it.price, 0) || 0;

      const updated = await api.updateStage({
        patient_id: activePatient.id,
        next_stage: nextStage,
        diagnosis: diagnosisText,
        prescription_json: presJson,
        bill_amount: totalAmount
      });
      setActivePatient(updated);
      setNotice(`Token ${updated.token_id} updated: ${nextStage.replace(/_/g, ' ')}`);
      fetchData();
      // verify billing record exists for this patient (for UI feedback)
      if (nextStage === 'WAITING_BILLING') {
        try {
          const pending = await api.getPendingBilling();
          const match = pending.find((r) => r.patient_id === updated.id && !r.is_paid);
          if (match) {
            setNotice(`Billing created for ${match.patient_name} (₹${match.total_bill_amount.toFixed(2)})`);
          } else {
            setNotice(`Patient moved to billing, but no billing record found yet.`);
          }
        } catch (err) {
          console.error('verify billing', err);
        }
      }
      setTimeout(() => setNotice(null), 4000);
      setIsSending(false);
    } catch (err: any) {
      console.error(err);
      setIsSending(false);
      const msg = err?.response?.data?.detail || err?.message || 'Failed to update patient stage';
      alert(msg);
    }
  };

  const handleTriggerEmergency = async () => {
    try {
      const res = await api.triggerEmergency({
        patient_name: 'Trauma Emergency Patient',
        age: 38,
        phone: '+1 (555) 911-0000',
        department_id: departments[0]?.id || 1
      });
      setNotice(`🚨 EMERGENCY TRIGGERED: Token ${res.token_id} created as Priority #1!`);
      fetchData();
    } catch (err) {
      console.error(err);
    }
  };

  // labs removed

  return (
    <div className="space-y-6 pb-12">
      
      {/* Header & Large Emergency Button */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight">Assistant Patient Flow Manager</h2>
          <p className="text-xs text-slate-500 mt-0.5">QR token verification, stage control, lab queue allocation, and prescription dispatch</p>
        </div>

        {/* Large Emergency Trigger Button */}
        <button
          onClick={handleTriggerEmergency}
          className="flex items-center space-x-2 bg-red-600 hover:bg-red-700 text-white font-extrabold text-xs px-5 py-3 rounded-2xl shadow-md transition border border-red-700 active:scale-95 self-start"
        >
          <Siren className="w-5 h-5 animate-pulse" />
          <span>🚨 EMERGENCY OVERRIDE</span>
        </button>
      </div>

      {notice && (
        <div className="p-4 bg-blue-50 border border-blue-200 text-blue-800 rounded-2xl flex items-center space-x-3 text-xs font-semibold shadow-sm animate-in fade-in">
          <CheckCircle2 className="w-5 h-5 text-blue-600 flex-shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Top Workstation: QR Scan & Call Next & Active Patient Stage Control */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Verification & Call Next Card */}
        <div className="clean-card p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <h3 className="text-sm font-bold text-slate-900 flex items-center space-x-2">
              <QrCode className="w-4 h-4 text-blue-600" />
              <span>1. Verify QR / Token</span>
            </h3>
            <button
              onClick={handleCallNext}
              className="bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold px-3 py-1.5 rounded-xl transition shadow-sm flex items-center space-x-1"
            >
              <PhoneCall className="w-3.5 h-3.5" />
              <span>Call Next Patient</span>
            </button>
          </div>

          <form onSubmit={handleVerifyQR} className="space-y-3">
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                placeholder="Scan / Enter Token (numeric)"
                value={tokenInput}
                onChange={(e) => setTokenInput(e.target.value)}
                className="w-full bg-slate-50 border border-slate-300 text-slate-900 text-xs rounded-xl pl-9 pr-3 py-2.5 focus:outline-none focus:border-blue-600 font-medium"
              />
            </div>
            <button
              type="submit"
              className="w-full bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold py-2.5 rounded-xl shadow-sm transition flex items-center justify-center space-x-2"
            >
              <UserCheck className="w-4 h-4" />
              <span>Verify & Load Patient</span>
            </button>
          </form>

          {/* View Lab Queues Quick Card */}
          {/* Lab queues removed for minimal prototype */}
        </div>

        {/* Selected Patient Stage Controls */}
        {activePatient ? (
          <div className="lg:col-span-2 clean-card p-6 space-y-5 bg-gradient-to-br from-white to-blue-50/20 border-blue-200">
            
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div>
                <span className="text-[10px] font-bold text-blue-600 uppercase tracking-widest">ACTIVE PATIENT WORKFLOW</span>
                <h3 className="text-xl font-black text-slate-900">{activePatient.full_name}</h3>
              </div>
              <div className="flex items-center space-x-2">
                <span className="text-2xl font-black font-mono text-blue-700">{activePatient.token_id}</span>
                <StageBadge stage={activePatient.stage} />
              </div>
            </div>

            {/* Patient Workflow Stage Action Buttons (4. Mark Arrived -> 5. Consult Started -> 6. Consult Completed -> 7. Send to Lab / Billing) */}
            <div className="space-y-3">
              <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">Patient Stage Actions</span>
              
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-bold">
                <button
                  onClick={() => handleUpdateStage('ARRIVED')}
                  className="bg-blue-50 hover:bg-blue-100 text-blue-700 p-2.5 rounded-xl border border-blue-200 transition"
                >
                  4. Mark Arrived
                </button>
                <button
                  onClick={() => handleUpdateStage('IN_DOCTOR_CONSULT')}
                  className="bg-teal-50 hover:bg-teal-100 text-teal-700 p-2.5 rounded-xl border border-teal-200 transition"
                >
                  5. Start Consult
                </button>
                <button
                  onClick={() => handleUpdateStage('CONSULT_COMPLETED')}
                  className="bg-emerald-50 hover:bg-emerald-100 text-emerald-700 p-2.5 rounded-xl border border-emerald-200 transition"
                >
                  6. Complete Consult
                </button>
                <button
                  onClick={() => handleUpdateStage('WAITING_BILLING')}
                  className="bg-purple-50 hover:bg-purple-100 text-purple-700 p-2.5 rounded-xl border border-purple-200 transition"
                >
                  13. Send to Billing
                </button>
              </div>
            </div>

            {/* Prescription Entry */}
            <div className="pt-3 border-t border-slate-200 space-y-3 text-xs font-medium">
              <span className="font-bold text-slate-900 uppercase tracking-wider">Prescription Entry</span>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-slate-700 mb-1 font-bold">Select Medicine</label>
                  <select
                    value={medName}
                    onChange={(e) => setMedName(e.target.value)}
                    className="w-full bg-white border border-slate-300 rounded-xl px-3 py-2 text-slate-900 focus:outline-none focus:border-blue-600"
                  >
                    <option value="Paracetamol 500mg">Paracetamol 500mg</option>
                    <option value="Amoxicillin 250mg">Amoxicillin 250mg Antibiotic</option>
                    <option value="Ibuprofen 400mg">Ibuprofen 400mg</option>
                    <option value="Vitamin C 500mg">Vitamin C 500mg</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-700 mb-1 font-bold">Medicine Quantity</label>
                  <input
                    type="number"
                    value={medQty}
                    onChange={(e) => setMedQty(Number(e.target.value))}
                    className="w-full bg-white border border-slate-300 rounded-xl px-3 py-2 text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>
                <div className="flex items-end space-x-2">
                  <button
                    type="button"
                    onClick={handleAddMedicine}
                    className="bg-slate-100 hover:bg-slate-200 text-slate-700 px-3 py-2 rounded-xl border border-slate-200 flex items-center space-x-2"
                  >
                    <Plus className="w-4 h-4" />
                    <span className="text-xs font-bold">Add</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleUpdateStage('WAITING_BILLING')}
                    disabled={isSending}
                    className={`flex-1 ${isSending ? 'bg-slate-300 cursor-wait' : 'bg-blue-600 hover:bg-blue-700'} text-white font-bold py-2.5 rounded-xl shadow-sm transition flex items-center justify-center space-x-2`}
                  >
                    <Send className="w-4 h-4" />
                    <span>{isSending ? 'Sending...' : 'Send Prescription to Billing/Pharmacy'}</span>
                  </button>
                </div>
              </div>
              {/* Prescription Items List */}
              {prescriptionItems.length > 0 && (
                <div className="pt-3">
                  <h4 className="text-xs font-bold text-slate-900 mb-2">Prescription Items</h4>
                  <div className="space-y-2">
                    {prescriptionItems.map((it, idx) => (
                      <div key={idx} className="p-3 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between">
                        <div>
                          <div className="font-bold text-slate-900">{it.name}</div>
                          <div className="text-[11px] text-slate-500">Qty: {it.qty} • ₹{it.price.toFixed(2)}</div>
                        </div>
                        <div className="font-mono font-bold text-teal-700">₹{(it.qty * it.price).toFixed(2)}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

          </div>
        ) : (
          <div className="lg:col-span-2 clean-card p-6 flex items-center justify-center text-slate-400 text-xs">
            Scan a QR token or click a patient from the master queue below.
          </div>
        )}

      </div>

      {/* Patient Queue Management Table */}
      <div className="clean-card p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-bold text-slate-900">Master Hospital Patient Queue</h3>
            <p className="text-xs text-slate-500">Filter by section to manage patient arrivals and stage progression</p>
          </div>

          <div className="flex items-center space-x-2 overflow-x-auto">
            <button
              onClick={() => { setSelectedStageFilter('WAITING'); setSelectedDeptId('ALL'); }}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition ${
                selectedStageFilter === 'WAITING' ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              Waiting
            </button>
            <button
              onClick={() => { setSelectedStageFilter('COMPLETED'); setSelectedDeptId('ALL'); }}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition ${
                selectedStageFilter === 'COMPLETED' ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              Completed
            </button>
            <button
              onClick={() => { setSelectedStageFilter('ALL'); setSelectedDeptId('ALL'); }}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition ${
                selectedStageFilter === 'ALL' ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              All
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-medium">
            <thead className="bg-slate-50 text-slate-500 uppercase font-bold border-b border-slate-200">
              <tr>
                <th className="p-3">Token</th>
                <th className="p-3">Patient Name</th>
                <th className="p-3">Department</th>
                <th className="p-3">Stage</th>
                <th className="p-3">Triage</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {patients.filter(p => selectedDeptId === 'ALL' || p.current_department_id === selectedDeptId).map((p) => (
                <tr key={p.id} className="hover:bg-slate-50 transition">
                  <td className="p-3 font-mono font-bold text-blue-700">{p.token_id}</td>
                  <td className="p-3 font-bold text-slate-900">{p.full_name}</td>
                  <td className="p-3 text-slate-600">{p.current_department_name || 'General'}</td>
                  <td className="p-3"><StageBadge stage={p.stage} /></td>
                  <td className="p-3"><TriageBadge priority={p.triage_priority} /></td>
                  <td className="p-3 text-right">
                    <button
                      onClick={() => setActivePatient(p)}
                      className="bg-slate-100 hover:bg-slate-200 text-blue-700 text-[11px] font-bold px-3 py-1.5 rounded-lg border border-slate-200 transition"
                    >
                      Load Patient
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
};
