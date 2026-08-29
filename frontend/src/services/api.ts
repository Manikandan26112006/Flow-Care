import axios from 'axios';
import type { Department, Doctor, Patient, QueueItem, LabRecommendation, MedicalRecord, AnalyticsOverview, NotificationItem } from '../types';

const API_BASE = 'http://localhost:8000/api';

export const api = {
  // Departments & Doctors
  getDepartments: async (): Promise<Department[]> => {
    const res = await axios.get(`${API_BASE}/departments`);
    return res.data;
  },
  getDoctors: async (): Promise<Doctor[]> => {
    const res = await axios.get(`${API_BASE}/doctors`);
    return res.data;
  },

  // Patients
  bookAppointment: async (payload: {
    full_name: string;
    age: number;
    gender: string;
    phone: string;
    department_id: number;
    doctor_id?: number;
    booking_date?: string;
    triage_priority: number;
    triage_reason?: string;
  }): Promise<Patient> => {
    const res = await axios.post(`${API_BASE}/patients/book`, payload);
    return res.data;
  },
  listPatients: async (stage?: string): Promise<Patient[]> => {
    const res = await axios.get(`${API_BASE}/patients`, { params: { stage } });
    return res.data;
  },
  lookupPatient: async (tokenOrId: string | number): Promise<Patient> => {
    const res = await axios.get(`${API_BASE}/patients/lookup/${tokenOrId}`);
    return res.data;
  },
  getNotifications: async (patientId: number): Promise<NotificationItem[]> => {
    const res = await axios.get(`${API_BASE}/notifications/${patientId}`);
    return res.data;
  },
  updateStage: async (payload: {
    patient_id: number;
    next_stage: string;
    assigned_doctor_id?: number;
    assigned_lab_id?: number;
    diagnosis?: string;
    lab_tests_ordered?: string;
    prescription_json?: string;
    bill_amount?: number;
  }): Promise<Patient> => {
    const res = await axios.post(`${API_BASE}/patients/stage`, payload);
    return res.data;
  },
  updateTriage: async (payload: {
    patient_id: number;
    triage_priority: number;
    triage_reason: string;
  }): Promise<Patient> => {
    const res = await axios.post(`${API_BASE}/patients/triage`, payload);
    return res.data;
  },

  // Queue & Rerouting
  getQueueItems: async (dept_id?: number, stage?: string): Promise<QueueItem[]> => {
    const res = await axios.get(`${API_BASE}/queue`, { params: { dept_id, stage } });
    return res.data;
  },
  rerouteLab: async (payload: {
    patient_id: number;
    target_lab_id: number;
    reason?: string;
  }) => {
    const res = await axios.post(`${API_BASE}/queue/reroute`, payload);
    return res.data;
  },

  // Emergency Alert
  triggerEmergency: async (payload: {
    patient_name: string;
    age: number;
    phone: string;
    department_id: number;
    triage_reason?: string;
  }) => {
    const res = await axios.post(`${API_BASE}/emergency/alert`, payload);
    return res.data;
  },

  // Billing & Pharmacy
  getPendingBilling: async (): Promise<MedicalRecord[]> => {
    const res = await axios.get(`${API_BASE}/billing/pending`);
    return res.data;
  },
  processPayment: async (payload: {
    patient_id: number;
    amount: number;
    payment_method: string;
  }) => {
    const res = await axios.post(`${API_BASE}/billing/pay`, payload);
    return res.data;
  },
  dispenseMedicines: async (payload: {
    patient_id: number;
    pharmacist_notes?: string;
  }) => {
    const res = await axios.post(`${API_BASE}/pharmacy/dispense`, payload);
    return res.data;
  },
  directPharmacyPurchase: async (payload: {
    patient_name: string;
    medicine_name: string;
    quantity: number;
    price_per_unit: number;
    payment_method: string;
  }) => {
    const res = await axios.post(`${API_BASE}/pharmacy/direct-purchase`, payload);
    return res.data;
  },

  // ML Analytics & Recommendations
  getAnalytics: async (): Promise<AnalyticsOverview> => {
    const res = await axios.get(`${API_BASE}/ml/analytics`);
    return res.data;
  },
  getRecommendations: async (): Promise<LabRecommendation[]> => {
    const res = await axios.get(`${API_BASE}/ml/recommendations`);
    return res.data;
  },
  getHourlyTrends: async () => {
    const res = await axios.get(`${API_BASE}/ml/hourly-trends`);
    return res.data;
  }
};
