import React, { useState, useEffect } from 'react';
import type { RoleType } from '../types';
import { wsClient } from '../services/websocket';
import { 
  Activity, 
  User, 
  ShieldAlert, 
  ClipboardList, 
  CreditCard, 
  Radio, 
  Siren 
} from 'lucide-react';

interface Props {
  currentRole: RoleType;
  onSelectRole: (role: RoleType) => void;
  onOpenEmergencyModal: () => void;
}

export const RoleSwitcher: React.FC<Props> = ({ 
  currentRole, 
  onSelectRole,
  onOpenEmergencyModal 
}) => {
  const [wsOnline, setWsOnline] = useState(false);

  useEffect(() => {
    wsClient.connect();
    const interval = setInterval(() => {
      setWsOnline(wsClient.getStatus());
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  const roles: { id: RoleType; label: string; icon: React.ReactNode }[] = [
    { id: 'ADMIN', label: 'ADMIN', icon: <ShieldAlert className="w-4 h-4" /> },
    { id: 'PATIENT', label: 'PATIENT', icon: <User className="w-4 h-4" /> },
    { id: 'ASSISTANT', label: 'ASSISTANT', icon: <ClipboardList className="w-4 h-4" /> },
    { id: 'BILLING', label: 'BILLING', icon: <CreditCard className="w-4 h-4" /> },
  ];

  return (
    <header className="sticky top-0 z-50 bg-white border-b border-slate-200 shadow-sm px-4 py-3">
      <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-3">
        
        {/* FLOWCARE Logo & Live Sync */}
        <div className="flex items-center space-x-3">
          <div className="bg-blue-600 p-2 rounded-xl text-white font-bold shadow-md shadow-blue-600/20">
            <Activity className="w-6 h-6 stroke-[2.5]" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-xl font-black tracking-tight text-slate-900 font-sans">
                FLOW<span className="text-blue-600">CARE</span>
              </h1>
              <span className="bg-blue-50 text-blue-700 text-[11px] px-2 py-0.5 rounded-md font-semibold border border-blue-200">
                Hospital Queue Engine
              </span>
            </div>
          </div>

          <div className="hidden lg:flex items-center space-x-1.5 ml-4 pl-4 border-l border-slate-200 text-xs text-slate-500">
            <Radio className={`w-3.5 h-3.5 ${wsOnline ? 'text-emerald-500 animate-pulse' : 'text-slate-400'}`} />
            <span>{wsOnline ? 'Live WebSocket Active' : 'Connecting...'}</span>
          </div>
        </div>

        {/* Global Navigation Role Switcher: ADMIN | PATIENT | ASSISTANT | BILLING */}
        <div className="flex items-center bg-slate-100 p-1 rounded-xl border border-slate-200">
          {roles.map((role) => {
            const isActive = currentRole === role.id;
            return (
              <button
                key={role.id}
                onClick={() => onSelectRole(role.id)}
                className={`flex items-center space-x-1.5 px-4 py-2 rounded-lg text-xs font-bold transition-all duration-150 ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/60'
                }`}
              >
                {role.icon}
                <span>{role.label}</span>
              </button>
            );
          })}
        </div>

        {/* Emergency Red Alert Button */}
        <button
          onClick={onOpenEmergencyModal}
          className="flex items-center space-x-2 bg-red-600 hover:bg-red-700 text-white text-xs font-bold px-4 py-2.5 rounded-xl shadow-sm transition border border-red-700 active:scale-95"
        >
          <Siren className="w-4 h-4 animate-pulse" />
          <span>🚨 EMERGENCY</span>
        </button>

      </div>
    </header>
  );
};
