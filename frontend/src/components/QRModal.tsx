import React from 'react';
import type { Patient } from '../types';
import { X, Download, CheckCircle2, Clock } from 'lucide-react';

interface QRModalProps {
  isOpen?: boolean;
  patient: Patient | null;
  onClose: () => void;
}

export const QRModal: React.FC<QRModalProps> = ({ isOpen = true, patient, onClose }) => {
  if (!patient || !isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm">
      <div className="bg-white w-full max-w-md rounded-3xl p-6 border border-slate-200 shadow-2xl relative animate-in fade-in zoom-in duration-150">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-slate-700 p-2 rounded-full hover:bg-slate-100 transition"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="text-center">
          <div className="inline-flex p-3 rounded-2xl bg-blue-50 text-blue-600 mb-2 border border-blue-100">
            <Download className="w-7 h-7" />
          </div>
          <h3 className="text-xl font-bold text-slate-900">Hospital Appointment Token</h3>
          <p className="text-xs text-slate-500 mt-0.5">Scan at reception or hospital kiosks</p>
        </div>

        {/* QR Card */}
        <div className="mt-5 bg-slate-50 border border-slate-200 p-6 rounded-2xl text-center space-y-4 shadow-inner">
          <div className="inline-block p-3 bg-white rounded-2xl shadow-md border border-slate-100">
            <div className="w-48 h-48 flex items-center justify-center bg-slate-100 text-slate-400 font-mono text-xs">
              QR feature removed — token only
            </div>
          </div>

          <div>
            <span className="text-xs font-bold uppercase text-blue-600 tracking-wider">TOKEN NUMBER</span>
            <h2 className="text-4xl font-extrabold text-slate-900 font-mono tracking-wider mt-0.5">{patient.token_id}</h2>
          </div>

          {/* Expected Time Window */}
          <div className="bg-blue-100/60 border border-blue-200 p-3 rounded-xl flex items-center justify-center space-x-2 text-xs font-bold text-blue-800">
            <Clock className="w-4 h-4 text-blue-600" />
            <span>Expected: {patient.expected_time_window || '4:00 PM – 4:30 PM'}</span>
          </div>

          <div className="pt-3 border-t border-slate-200 grid grid-cols-2 gap-2 text-left text-xs">
            <div>
              <span className="text-slate-500 font-medium">Patient:</span>
              <p className="font-bold text-slate-900 truncate">{patient.full_name}</p>
            </div>
            <div>
              <span className="text-slate-500 font-medium">Department:</span>
              <p className="font-bold text-blue-700 truncate">{patient.current_department_name || 'General OPD'}</p>
            </div>
          </div>
        </div>

        <div className="mt-5 flex items-center justify-between gap-3">
          <button
            onClick={() => window.print()}
            className="flex-1 flex items-center justify-center space-x-2 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-bold py-3 rounded-xl border border-slate-200 transition"
          >
            <Download className="w-4 h-4" />
            <span>Print Token</span>
          </button>
          <button
            onClick={onClose}
            className="flex-1 flex items-center justify-center space-x-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold py-3 rounded-xl shadow-md transition"
          >
            <CheckCircle2 className="w-4 h-4" />
            <span>Done</span>
          </button>
        </div>

      </div>
    </div>
  );
};
