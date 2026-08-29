import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { Patient, Department, Doctor, NotificationItem, WebSocketEvent } from '../types';
import { StageBadge } from '../components/QueueBadge';
// QR modal removed per kiosk simplification
import { 
  Calendar, 
  Search, 
  Bell, 
  ArrowRight,
  Clock,
  AlertTriangle,
  Siren,
  CheckCircle2
} from 'lucide-react';
import { wsClient } from '../services/websocket';

export const PatientPortal: React.FC = () => {
  const [activePatient, setActivePatient] = useState<Patient | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [searchToken, setSearchToken] = useState('');
  // QR modal removed
  const [bookingLoading, setBookingLoading] = useState(false);

  // Booking Form State
  const [fullName, setFullName] = useState('');
  const [age, setAge] = useState<number>(35);
  const [gender, setGender] = useState('Female');
  const [phone, setPhone] = useState('+1 (555) 234-5678');
  const [deptId, setDeptId] = useState<number>(1);
  const [docId, setDocId] = useState<number | undefined>(undefined);
  const [bookingDate, setBookingDate] = useState('2026-08-29');
  const [reason, setReason] = useState('General medical checkup');
  const [whatsappMsg, setWhatsappMsg] = useState<string | null>(null);

  // Notifications List State
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  const notificationStyle = (type: NotificationItem['type']) => {
    if (type === 'EMERGENCY') return { color: 'bg-red-50 text-red-800 border-red-200', icon: Siren };
    if (type === 'DELAY') return { color: 'bg-amber-50 text-amber-800 border-amber-200', icon: AlertTriangle };
    if (type === 'TOKEN_CALLED') return { color: 'bg-teal-50 text-teal-800 border-teal-200', icon: Bell };
    return { color: 'bg-blue-50 text-blue-800 border-blue-200', icon: CheckCircle2 };
  };

  const formatNotificationTime = (createdAt: string) => {
    const minutes = Math.max(0, Math.floor((Date.now() - new Date(createdAt).getTime()) / 60000));
    return minutes < 1 ? 'Just now' : `${minutes} min${minutes === 1 ? '' : 's'} ago`;
  };

  const fetchData = async () => {
    try {
      const [depts, docs] = await Promise.all([
        api.getDepartments(),
        api.getDoctors()
      ]);
      setDepartments(depts);
      setDoctors(docs);
      if (depts.length > 0 && !deptId) {
        setDeptId(depts[0].id);
      }
      
      if (!activePatient) {
        const patients = await api.listPatients();
        if (patients.length > 0) {
          setActivePatient(patients[0]);
        }
      } else {
        const updated = await api.lookupPatient(activePatient.token_id);
        setActivePatient(updated);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (!activePatient) return;
    api.getNotifications(activePatient.id).then(setNotifications).catch(console.error);
    const unsubscribe = wsClient.subscribe((event: WebSocketEvent) => {
      if (event.type === 'NOTIFICATION_CREATED' && event.patient_id === activePatient.id && event.notification) {
        setNotifications((current) => [event.notification!, ...current.filter((item) => item.id !== event.notification!.id)]);
      }
    });
    return unsubscribe;
  }, [activePatient?.id]);

  const handleBook = async (e: React.FormEvent) => {
    e.preventDefault();
    setBookingLoading(true);
    try {
      const newP = await api.bookAppointment({
        full_name: fullName,
        age: Number(age),
        gender,
        phone,
        department_id: Number(deptId),
        doctor_id: docId ? Number(docId) : undefined,
        booking_date: bookingDate,
        triage_priority: 4
      });
      setActivePatient(newP);
      // show simulated WhatsApp confirmation if present
      if ((newP as any).simulated_whatsapp) {
        setWhatsappMsg((newP as any).simulated_whatsapp as string);
        setTimeout(() => setWhatsappMsg(null), 8000);
      }

      const persisted = await api.getNotifications(newP.id);
      setNotifications(persisted);
    } catch (err) {
      console.error(err);
    } finally {
      setBookingLoading(false);
    }
  };

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchToken) return;
    try {
      const p = await api.lookupPatient(searchToken);
      setActivePatient(p);
    } catch (err) {
      alert('Patient Token not found. Try a numeric token like 1 or 2');
    }
  };

  const filteredDoctors = doctors.filter(d => d.department_id === deptId);

  return (
    <div className="space-y-6 pb-12">
      
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight">Patient Portal & Live Queue Tracker</h2>
          <p className="text-xs text-slate-500 mt-0.5">Track token position, QR check-in, dynamic wait times, and hospital alerts</p>
        </div>

        {/* Token Search Bar */}
        <form onSubmit={handleLookup} className="flex items-center space-x-2">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Enter Token (e.g. 1)"
              value={searchToken}
              onChange={(e) => setSearchToken(e.target.value)}
              className="bg-white border border-slate-300 text-slate-900 text-xs rounded-xl pl-9 pr-3 py-2 focus:outline-none focus:border-blue-600 w-44 sm:w-56 shadow-sm"
            />
          </div>
          <button
            type="submit"
            className="bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold px-3.5 py-2 rounded-xl transition shadow-sm"
          >
            Track
          </button>
        </form>
      </div>

      {/* Active Token Card & Dynamic Queue Metrics */}
      {activePatient && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Active Digital Token & QR Banner */}
          <div className="clean-card p-6 bg-gradient-to-b from-white to-blue-50/40 border-blue-200 relative flex flex-col justify-between shadow-md">
            <div className="flex items-center justify-between border-b border-slate-200 pb-4">
              <div>
                <span className="text-[10px] font-bold text-blue-700 uppercase tracking-widest">DIGITAL TOKEN</span>
                <h3 className="text-4xl font-black text-slate-900 font-mono tracking-wider mt-0.5">{activePatient.token_id}</h3>
              </div>
              {/* QR code removed for kiosk simplification */}
            </div>

            {/* Expected Time Window */}
            <div className="mt-4 bg-blue-600 text-white p-3 rounded-xl flex items-center justify-between text-xs font-bold shadow-sm">
              <div className="flex items-center space-x-2">
                <Clock className="w-4 h-4 text-blue-200" />
                <span>Expected Time:</span>
              </div>
              <span>{activePatient.expected_time_window || '4:00 PM – 4:30 PM'}</span>
            </div>

            <div className="my-4 space-y-2 text-xs font-medium">
              <div className="flex justify-between">
                <span className="text-slate-500">Patient:</span>
                <span className="font-bold text-slate-900">{activePatient.full_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Department:</span>
                <span className="font-bold text-blue-700">{activePatient.current_department_name || 'General OPD'}</span>
              </div>
              <div className="flex justify-between items-center pt-2 border-t border-slate-200">
                <span className="text-slate-500">Stage:</span>
                <StageBadge stage={activePatient.stage} />
              </div>
            </div>

            {/* QR actions removed */}
          </div>

          {/* Dynamic Queue Status Metrics */}
          <div className="lg:col-span-2 clean-card p-6 space-y-5">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-lg font-bold text-slate-900">Live Hospital Queue Status</h3>
                <p className="text-xs text-slate-500">Dynamic wait times update automatically as patients are called</p>
              </div>
              <span className="bg-blue-50 text-blue-700 text-xs font-bold px-3 py-1 rounded-full border border-blue-200">
                {activePatient.status_message}
              </span>
            </div>

            {/* 4 Metric Boxes */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
              <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200">
                <span className="text-[10px] font-bold text-slate-500 uppercase">Your Token</span>
                <p className="text-2xl font-black text-slate-900 font-mono mt-0.5">{activePatient.token_id}</p>
              </div>

              <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200">
                <span className="text-[10px] font-bold text-slate-500 uppercase">Currently Serving</span>
                <p className="text-2xl font-black text-blue-600 font-mono mt-0.5">{String(activePatient.currently_serving_token ?? '-')}</p>
              </div>

              <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200">
                <span className="text-[10px] font-bold text-slate-500 uppercase">Patients Ahead</span>
                <p className="text-2xl font-black text-amber-600 mt-0.5">{activePatient.patients_ahead || 8}</p>
              </div>

              <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200">
                <span className="text-[10px] font-bold text-slate-500 uppercase">Est. Waiting Time</span>
                <p className="text-2xl font-black text-teal-600 mt-0.5">{activePatient.estimated_wait_mins} min</p>
              </div>
            </div>

            {/* Notifications Box */}
            <div className="pt-2">
              <h4 className="text-xs font-bold text-slate-900 flex items-center space-x-2 mb-3">
                <Bell className="w-4 h-4 text-blue-600" />
                <span>Hospital Live Notifications</span>
              </h4>
              <div className="space-y-2">
                {notifications.map((n) => {
                  const style = notificationStyle(n.type);
                  const Icon = style.icon;
                  return <div key={n.id} className={`p-3 rounded-xl border ${style.color} flex items-center justify-between text-xs font-medium`}>
                    <div className="flex items-center space-x-2">
                      <Icon className="w-4 h-4 flex-shrink-0" />
                      <span>{n.message}</span>
                    </div>
                    <span className="text-[10px] opacity-75 font-mono">{formatNotificationTime(n.created_at)}</span>
                  </div>;
                })}
                {notifications.length === 0 && <div className="text-xs text-slate-500">No notifications yet.</div>}
              </div>
            </div>

          </div>

        </div>
      )}

      {/* Appointment Booking Form */}
      <div className="clean-card p-6 max-w-3xl mx-auto">
        <div className="flex items-center space-x-3 mb-5 border-b border-slate-100 pb-4">
          <div className="p-3 bg-blue-50 text-blue-600 rounded-2xl border border-blue-100">
            <Calendar className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-900">Book Walk-in / Online Appointment</h3>
            <p className="text-xs text-slate-500">Select department, doctor and date to issue a token</p>
          </div>
        </div>

        <form onSubmit={handleBook} className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs font-medium">
          <div>
            <label className="block text-slate-700 mb-1">Full Name <span className="text-red-500">*</span></label>
            <input
              type="text"
              required
              placeholder="e.g. John Doe"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-blue-600"
            />
          </div>

          <div>
            <label className="block text-slate-700 mb-1">Contact Phone <span className="text-red-500">*</span></label>
            <input
              type="text"
              required
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-blue-600"
            />
          </div>

          <div>
            <label className="block text-slate-700 mb-1">Age <span className="text-red-500">*</span></label>
            <input
              type="number"
              required
              value={age}
              onChange={(e) => setAge(Number(e.target.value))}
              className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-blue-600"
            />
          </div>

          <div>
            <label className="block text-slate-700 mb-1">Gender</label>
            <select
              value={gender}
              onChange={(e) => setGender(e.target.value)}
              className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-blue-600"
            >
              <option value="Female">Female</option>
              <option value="Male">Male</option>
              <option value="Other">Other</option>
            </select>
          </div>

          <div>
            <label className="block text-slate-700 mb-1">Department</label>
            <select
              value={deptId}
              onChange={(e) => setDeptId(Number(e.target.value))}
              className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-blue-600"
            >
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.location})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-slate-700 mb-1">Doctor (Optional)</label>
            <select
              value={docId || ''}
              onChange={(e) => setDocId(e.target.value ? Number(e.target.value) : undefined)}
              className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-blue-600"
            >
              <option value="">Any Available Doctor</option>
              {filteredDoctors.map((doc) => (
                <option key={doc.id} value={doc.id}>
                  {doc.name} ({doc.specialization})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-slate-700 mb-1">Appointment Date</label>
            <input
              type="date"
              required
              value={bookingDate}
              onChange={(e) => setBookingDate(e.target.value)}
              className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-blue-600"
            />
          </div>

          {/* Preferred Time removed from kiosk */}

          <div className="sm:col-span-2">
            <label className="block text-slate-700 mb-1">Reason / Symptoms</label>
            <textarea
              rows={2}
              required
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 focus:outline-none focus:border-blue-600"
            />
          </div>

          <div className="sm:col-span-2 pt-2">
            <button
              type="submit"
              disabled={bookingLoading}
              className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs py-3.5 rounded-xl shadow-sm transition flex items-center justify-center space-x-2"
            >
              <span>{bookingLoading ? 'Issuing Token...' : 'Confirm Appointment & Issue Token'}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </form>
      </div>

      {/* WhatsApp simulated confirmation */}
      {whatsappMsg && (
        <div className="fixed bottom-6 right-6 bg-green-50 border border-green-200 text-green-800 p-4 rounded-xl shadow-md text-sm">
          <strong>WhatsApp:</strong> {whatsappMsg}
        </div>
      )}

    </div>
  );
};
