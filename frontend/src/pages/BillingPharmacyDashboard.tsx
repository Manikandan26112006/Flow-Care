import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { MedicalRecord } from '../types';
import { 
  CreditCard, 
  Pill, 
  CheckCircle2, 
  Receipt, 
  PackageCheck,
  ShoppingBag
} from 'lucide-react';

export const BillingPharmacyDashboard: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'BILLING' | 'PHARMACY' | 'DIRECT_PURCHASE'>('BILLING');
  const [records, setRecords] = useState<MedicalRecord[]>([]);
  const [selectedRecord, setSelectedRecord] = useState<MedicalRecord | null>(null);
  const [paymentMethod, setPaymentMethod] = useState('CASH');
  
  const pharmacistNotes = 'Verified dosage & expiry dates. Patient instructed on usage.';
  const [notice, setNotice] = useState<string | null>(null);

  // Direct Pharmacy Purchase Form State
  const [directName, setDirectName] = useState('Walk-in Customer');
  const [directMed, setDirectMed] = useState('Paracetamol 500mg');
  const [directQty, setDirectQty] = useState<number>(2);
  const directPrice = 12.50;

  const fetchData = async () => {
    try {
      const pending = await api.getPendingBilling();
      setRecords(pending);
      if (pending.length > 0 && !selectedRecord) {
        setSelectedRecord(pending[0]);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchData();
    const timer = setInterval(fetchData, 6000);
    return () => clearInterval(timer);
  }, []);

  // inline payment handlers are used in the UI (Pay Cash / Pay UPI buttons)

  const handleDispenseMedicines = async () => {
    if (!selectedRecord) return;
    try {
      await api.dispenseMedicines({
        patient_id: selectedRecord.patient_id,
        pharmacist_notes: pharmacistNotes
      });
      setNotice(`Medicines collected & checkout complete for ${selectedRecord.patient_name} (${selectedRecord.patient_token})!`);
      fetchData();
      setTimeout(() => setNotice(null), 4000);
    } catch (err) {
      console.error(err);
    }
  };

  const handleDirectPurchase = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.directPharmacyPurchase({
        patient_name: directName,
        medicine_name: directMed,
        quantity: Number(directQty),
        price_per_unit: Number(directPrice),
        payment_method: paymentMethod
      });
      setNotice(`Direct OTC Purchase Token ${res.token_id} paid (₹${Number(res.total_amount).toFixed(2)}). Medicine collected!`);
      fetchData();
      setTimeout(() => setNotice(null), 4000);
    } catch (err) {
      console.error(err);
    }
  };

  const pendingBilling = records.filter(r => !r.is_paid);
  const pendingPharmacy = records.filter(r => r.is_paid && !r.is_dispensed);

  const parsePrescriptionJson = (r: MedicalRecord) => {
    try {
      if (!r.prescription_json) return [];
      const parsed = JSON.parse(r.prescription_json as any);
      if (Array.isArray(parsed)) return parsed;
      return [];
    } catch (e) {
      return [];
    }
  };

  return (
    <div className="space-y-6 pb-12">
      
      {/* Header & Tab Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight">Billing & Pharmacy Center</h2>
          <p className="text-xs text-slate-500 mt-0.5">Prescription billing, payment processing, medicine collection, and direct OTC purchase</p>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center bg-slate-100 p-1 rounded-2xl border border-slate-200 self-start">
          <button
            onClick={() => setActiveTab('BILLING')}
            className={`flex items-center space-x-2 px-3.5 py-2 rounded-xl text-xs font-bold transition ${
              activeTab === 'BILLING' 
                ? 'bg-blue-600 text-white shadow-sm' 
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <CreditCard className="w-4 h-4" />
            <span>Prescription Billing ({pendingBilling.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('PHARMACY')}
            className={`flex items-center space-x-2 px-3.5 py-2 rounded-xl text-xs font-bold transition ${
              activeTab === 'PHARMACY' 
                ? 'bg-teal-600 text-white shadow-sm' 
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Pill className="w-4 h-4" />
            <span>Pharmacy Pickup ({pendingPharmacy.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('DIRECT_PURCHASE')}
            className={`flex items-center space-x-2 px-3.5 py-2 rounded-xl text-xs font-bold transition ${
              activeTab === 'DIRECT_PURCHASE' 
                ? 'bg-emerald-600 text-white shadow-sm' 
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <ShoppingBag className="w-4 h-4" />
            <span>Direct Purchase</span>
          </button>
        </div>
      </div>

      {notice && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl flex items-center space-x-3 text-xs font-semibold shadow-sm animate-in fade-in">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Main Workstation: show only the active tab's column */}
      <div className="grid grid-cols-1 gap-6">
        {/* Status Column: Pending bills with Cash/UPI actions (Prescription Billing) */}
        {activeTab === 'BILLING' && (
          <div className="clean-card p-5 space-y-3">
          <h3 className="text-sm font-bold text-slate-900">Status (Pending Bills)</h3>
          <div className="space-y-2 max-h-[620px] overflow-y-auto pr-1">
            {pendingBilling.length === 0 ? (
              <p className="text-xs text-slate-500 py-8 text-center">No pending bills.</p>
            ) : (
              pendingBilling.map((r) => (
                <div key={r.id} className="p-4 rounded-2xl border bg-white border-slate-200">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <div>
                      <div className="font-bold text-slate-900">{r.patient_name}</div>
                      <div className="text-[11px] text-slate-500">₹{r.total_bill_amount.toFixed(2)}</div>
                    </div>
                    <div className="text-right">
                      <div className="font-mono font-bold text-blue-700">{r.patient_token}</div>
                    </div>
                  </div>
                      {/** show prescription items if present */}
                      {parsePrescriptionJson(r).length > 0 && (
                        <div className="mt-3 text-xs text-slate-700">
                          <div className="font-bold text-slate-900 mb-1">Prescription</div>
                          <div className="space-y-1">
                            {parsePrescriptionJson(r).map((it: any, i: number) => (
                              <div key={i} className="flex items-center justify-between bg-slate-50 p-2 rounded-xl border border-slate-100">
                                <div className="text-sm font-medium">{it.name || it.medicine_name || 'Medicine'}</div>
                                <div className="text-[12px] text-slate-500">Qty: {it.qty ?? it.quantity ?? 1}</div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      <div className="mt-3 flex gap-2">
                        <button className="flex-1 bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold py-2 rounded-xl" onClick={async () => { await api.processPayment({ patient_id: r.patient_id, amount: r.total_bill_amount, payment_method: 'CASH' }); fetchData(); }}>
                          Pay Cash
                        </button>
                        <button className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold py-2 rounded-xl" onClick={async () => { await api.processPayment({ patient_id: r.patient_id, amount: r.total_bill_amount, payment_method: 'UPI' }); fetchData(); }}>
                          Pay UPI
                        </button>
                      </div>
                </div>
              ))
            )}
          </div>
          </div>
        )}

        {/* Direct Column: Walk-in OTC purchase */}
        {activeTab === 'DIRECT_PURCHASE' && (
          <div className="clean-card p-6">
          <h3 className="text-sm font-bold text-slate-900">Direct (Walk-in OTC)</h3>
          <form onSubmit={handleDirectPurchase} className="space-y-4 text-xs font-medium mt-4">
            <div>
              <label className="block text-slate-700 mb-1 font-bold">Buyer / Patient Name</label>
              <input
                type="text"
                required
                value={directName}
                onChange={(e) => setDirectName(e.target.value)}
                className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-emerald-600"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-slate-700 mb-1 font-bold">Select Medicine</label>
                <select
                  value={directMed}
                  onChange={(e) => setDirectMed(e.target.value)}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-emerald-600"
                >
                  <option value="Paracetamol 500mg">Paracetamol 500mg (₹6.25)</option>
                  <option value="Amoxicillin 250mg">Amoxicillin 250mg (₹14.00)</option>
                  <option value="Cough Syrup 100ml">Cough Syrup 100ml (₹9.50)</option>
                  <option value="Vitamin C 500mg">Vitamin C 500mg (₹8.00)</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-700 mb-1 font-bold">Select Quantity</label>
                <input
                  type="number"
                  min={1}
                  max={20}
                  value={directQty}
                  onChange={(e) => setDirectQty(Number(e.target.value))}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-emerald-600"
                />
              </div>
            </div>

            <div className="bg-emerald-50 border border-emerald-200 p-4 rounded-xl flex items-center justify-between text-sm font-bold text-emerald-900">
              <span>Total Price Payable:</span>
              <span className="text-emerald-700 text-lg">₹{(directQty * directPrice).toFixed(2)}</span>
            </div>

            <div className="flex gap-2">
              <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)} className="flex-1 bg-white border border-slate-300 rounded-xl px-3 py-2.5 text-slate-900 focus:outline-none">
                <option value="CASH">Cash</option>
                <option value="UPI">UPI</option>
              </select>
              <button type="submit" className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-2.5 rounded-xl">Pay & Collect</button>
            </div>
          </form>
          </div>
        )}

        {/* History Column: Completed / Paid transactions (Pharmacy / History) */}
        {activeTab === 'PHARMACY' && (
          <div className="clean-card p-5 space-y-3">
          <h3 className="text-sm font-bold text-slate-900">History (Completed Transactions)</h3>
          <div className="space-y-2 max-h-[620px] overflow-y-auto pr-1 mt-2">
            {records.filter(r => r.is_paid).length === 0 ? (
              <p className="text-xs text-slate-500 py-8 text-center">No completed transactions.</p>
            ) : (
              records.filter(r => r.is_paid).map((r) => (
                <div key={r.id} className="p-3 rounded-2xl border bg-white border-slate-200">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <div className="font-bold text-slate-900">{r.patient_name}</div>
                    <div className="font-mono font-bold text-blue-700">{r.patient_token}</div>
                  </div>
                  <div className="text-[11px] text-slate-500">Paid: ₹{r.total_bill_amount.toFixed(2)}</div>
                </div>
              ))
            )}
          </div>
          </div>
        )}
      </div>

      {/* Pharmacy Pickup Workstation */}
      {activeTab === 'PHARMACY' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="clean-card p-5 space-y-3">
            <h3 className="text-sm font-bold text-slate-900 flex items-center justify-between">
              <span>Paid Prescription Pickup Queue</span>
              <span className="bg-teal-50 text-teal-700 px-2.5 py-0.5 rounded-full text-xs font-bold border border-teal-200">
                {pendingPharmacy.length} Ready
              </span>
            </h3>

            <div className="space-y-2 max-h-[450px] overflow-y-auto pr-1">
              {pendingPharmacy.length === 0 ? (
                <p className="text-xs text-slate-500 py-8 text-center">No paid prescriptions pending pickup.</p>
              ) : (
                pendingPharmacy.map((r) => (
                  <div
                    key={r.id}
                    onClick={() => setSelectedRecord(r)}
                    className={`p-4 rounded-2xl border cursor-pointer transition ${
                      selectedRecord?.id === r.id
                        ? 'bg-teal-50/80 border-teal-400 text-slate-900 shadow-sm'
                        : 'bg-white border-slate-200 hover:border-slate-300 text-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="font-bold text-slate-900">{r.patient_name}</span>
                      <span className="font-mono font-bold text-teal-700">{r.patient_token}</span>
                    </div>
                    <p className="text-[11px] text-emerald-600 font-bold flex items-center space-x-1 mt-1">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Payment Confirmed (₹{r.total_bill_amount})</span>
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>

          {selectedRecord ? (
            <div className="lg:col-span-2 clean-card p-6 space-y-6 bg-gradient-to-br from-white to-teal-50/30 border-teal-200 shadow-md">
              <div className="flex items-center justify-between border-b border-slate-200 pb-4">
                <div>
                  <span className="text-[10px] font-bold text-teal-700 uppercase tracking-widest">PHARMACY DISPENSER</span>
                  <h3 className="text-2xl font-black text-slate-900">{selectedRecord.patient_name}</h3>
                </div>
                <span className="text-3xl font-black font-mono text-teal-700">{selectedRecord.patient_token}</span>
              </div>

              <div className="bg-white p-4 rounded-2xl border border-slate-200 space-y-3 text-xs font-medium">
                <h4 className="font-bold text-slate-900 uppercase tracking-wider text-[11px]">Prescription Medicines Checklist</h4>
                <div className="space-y-2">
                  {selectedRecord && parsePrescriptionJson(selectedRecord).length > 0 ? (
                    parsePrescriptionJson(selectedRecord).map((it: any, idx: number) => (
                      <div key={idx} className="p-3 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between">
                        <div>
                          <p className="font-bold text-slate-900">{it.name || it.medicine_name || 'Medicine'}</p>
                          <span className="text-[10px] text-slate-500">{it.dosage || it.notes || ''}</span>
                        </div>
                        <span className="font-mono font-bold text-teal-700">Qty: {it.qty ?? it.quantity ?? 1}</span>
                      </div>
                    ))
                  ) : (
                    <p className="text-xs text-slate-500">No prescription items recorded.</p>
                  )}
                </div>
              </div>

              <button
                onClick={handleDispenseMedicines}
                className="w-full bg-teal-600 hover:bg-teal-700 text-white font-bold text-xs py-3.5 rounded-xl shadow-sm transition flex items-center justify-center space-x-2"
              >
                <PackageCheck className="w-4 h-4" />
                <span>Mark Medicine Collected & Complete Patient Checkout</span>
              </button>
            </div>
          ) : (
            <div className="lg:col-span-2 clean-card p-6 flex items-center justify-center text-slate-400 text-xs">
              Select a prescription from the queue to dispense medicines.
            </div>
          )}
        </div>
      )}

      {/* Direct Pharmacy Purchase Workstation */}
      {activeTab === 'DIRECT_PURCHASE' && (
        <div className="clean-card p-6 max-w-2xl mx-auto space-y-5">
          <div className="flex items-center space-x-3 border-b border-slate-100 pb-4">
            <div className="p-3 bg-emerald-50 text-emerald-600 rounded-2xl border border-emerald-100">
              <ShoppingBag className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-slate-900">Direct OTC Pharmacy Purchase</h3>
              <p className="text-xs text-slate-500">Instant walk-in medicine purchase without prior doctor consultation</p>
            </div>
          </div>

          <form onSubmit={handleDirectPurchase} className="space-y-4 text-xs font-medium">
            <div>
              <label className="block text-slate-700 mb-1 font-bold">Buyer / Patient Name</label>
              <input
                type="text"
                required
                value={directName}
                onChange={(e) => setDirectName(e.target.value)}
                className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-emerald-600"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-slate-700 mb-1 font-bold">Select Medicine</label>
                <select
                  value={directMed}
                  onChange={(e) => setDirectMed(e.target.value)}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-emerald-600"
                >
                  <option value="Paracetamol 500mg">Paracetamol 500mg (₹6.25)</option>
                  <option value="Amoxicillin 250mg">Amoxicillin 250mg (₹14.00)</option>
                  <option value="Cough Syrup 100ml">Cough Syrup 100ml (₹9.50)</option>
                  <option value="Vitamin C 500mg">Vitamin C 500mg (₹8.00)</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-700 mb-1 font-bold">Select Quantity</label>
                <input
                  type="number"
                  min={1}
                  max={20}
                  value={directQty}
                  onChange={(e) => setDirectQty(Number(e.target.value))}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-emerald-600"
                />
              </div>
            </div>

            <div className="bg-emerald-50 border border-emerald-200 p-4 rounded-xl flex items-center justify-between text-sm font-bold text-emerald-900">
              <span>Total Price Payable:</span>
              <span className="text-emerald-700 text-lg">₹{(directQty * directPrice).toFixed(2)}</span>
            </div>

            <button
              type="submit"
              className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-3.5 rounded-xl shadow-sm transition flex items-center justify-center space-x-2"
            >
              <Receipt className="w-4 h-4" />
              <span>Generate Bill, Pay & Collect Medicine</span>
            </button>
          </form>
        </div>
      )}

    </div>
  );
};
