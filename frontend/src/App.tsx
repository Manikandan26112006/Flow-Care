import React, { useState, useEffect } from 'react';
import type { RoleType, Department, WebSocketEvent } from './types';
import { RoleSwitcher } from './components/RoleSwitcher';
import { EmergencyAlertModal } from './components/EmergencyAlertModal';
import { AdminDashboard } from './pages/AdminDashboard';
import { PatientPortal } from './pages/PatientPortal';
import { AssistantDashboard } from './pages/AssistantDashboard';
import { BillingPharmacyDashboard } from './pages/BillingPharmacyDashboard';
import { api } from './services/api';
import { wsClient } from './services/websocket';

export const App: React.FC = () => {
  const [currentRole, setCurrentRole] = useState<RoleType>('ADMIN');
  const [departments, setDepartments] = useState<Department[]>([]);
  const [showEmergencyModal, setShowEmergencyModal] = useState(false);
  const [emergencyBroadcast, setEmergencyBroadcast] = useState<any>(null);

  useEffect(() => {
    // Load departments
    api.getDepartments().then(setDepartments).catch(console.error);

    // Subscribe to real-time WebSocket events
    const unsubscribe = wsClient.subscribe((event: WebSocketEvent) => {
      if (event.type === 'EMERGENCY_BROADCAST') {
        setEmergencyBroadcast({
          title: event.title,
          token_id: event.token_id,
          patient_name: event.patient_name,
          location: event.location,
          triage_reason: event.triage_reason,
          message: event.message
        });
        setShowEmergencyModal(true);
      }
    });

    return () => unsubscribe();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col font-sans">
      
      {/* Sticky Role Switcher Header (DEMO MODE) */}
      <RoleSwitcher
        currentRole={currentRole}
        onSelectRole={(role) => setCurrentRole(role)}
        onOpenEmergencyModal={() => {
          setEmergencyBroadcast(null);
          setShowEmergencyModal(true);
        }}
      />

      {/* Role Dashboard Views */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 pt-6">
        {currentRole === 'ADMIN' && <AdminDashboard />}
        {currentRole === 'PATIENT' && <PatientPortal />}
        {currentRole === 'ASSISTANT' && <AssistantDashboard />}
        {currentRole === 'BILLING' && <BillingPharmacyDashboard />}
      </main>

      {/* Global Emergency Alert Modal */}
      <EmergencyAlertModal
        isOpen={showEmergencyModal}
        onClose={() => {
          setShowEmergencyModal(false);
          setEmergencyBroadcast(null);
        }}
        departments={departments}
        broadcastData={emergencyBroadcast}
      />

      {/* Footer */}
      <footer className="border-t border-slate-900 bg-slate-950 py-4 text-center text-xs text-slate-400">
        <p>FlowCare Smart Hospital Queue & Patient Flow System • Hackathon Edition</p>
      </footer>

    </div>
  );
};

export default App;
