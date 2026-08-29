export type RoleType = 'ADMIN' | 'PATIENT' | 'ASSISTANT' | 'BILLING';

export interface Department {
  id: number;
  name: string;
  code: string;
  dept_type: 'OPD' | 'LAB' | 'BILLING' | 'PHARMACY';
  location: string;
  total_capacity: number;
  active_staff: number;
  avg_service_time_mins: number;
  current_queue_count: number;
  estimated_dept_wait_mins: number;
  congestion_level: 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL';
  utilization_pct: number;
  is_active: boolean;
}

export interface Doctor {
  id: number;
  name: string;
  specialization: string;
  room_number: string;
  department_id: number;
  status: string;
  avg_consult_time_mins: number;
}

export interface Patient {
  id: number;
  token_id: number;
  full_name: string;
  age: number;
  gender: string;
  phone: string;
  stage: string;
  triage_priority: 1 | 2 | 3 | 4; // 1: Emergency, 2: High, 3: Medium, 4: Low
  booking_date?: string;
  expected_time_window?: string;
  current_department_id?: number;
  current_department_name?: string;
  assigned_doctor_id?: number;
  assigned_doctor_name?: string;
  emergency_flag: boolean;
  queue_position?: number;
  currently_serving_token?: number;
  patients_ahead: number;
  estimated_wait_mins: number;
  status_message: string;
  created_at: string;
}

export interface QueueItem {
  id: number;
  patient_id: number;
  patient_name: string;
  patient_token: number;
  department_id: number;
  department_name: string;
  stage: string;
  position: number;
  status: string;
  estimated_wait_mins: number;
  priority_score: number;
  entry_time: string;
}

export interface LabRecommendation {
  id: number;
  patient_id: number;
  patient_name: string;
  patient_token: number;
  source_lab_name: string;
  source_lab_queue: number;
  source_lab_wait: number;
  target_lab_id: number;
  target_lab_name: string;
  target_lab_queue: number;
  target_lab_wait: number;
  reason: string;
  why_explanation: string;
  wait_savings_mins: number;
  status: 'PENDING' | 'ACCEPTED' | 'DECLINED';
}

export interface MedicalRecord {
  id: number;
  patient_id: number;
  patient_name: string;
  patient_token: number;
  doctor_notes?: string;
  diagnosis?: string;
  lab_tests_ordered?: string;
  prescription_json?: string;
  total_bill_amount: number;
  is_paid: boolean;
  payment_method?: string;
  is_dispensed: boolean;
  pharmacist_notes?: string;
  created_at: string;
}

export interface AnalyticsOverview {
  patients_inside: number;
  waiting_patients: number;
  currently_serving_count: number;
  emergency_cases_count: number;
  total_patients_today: number;
  avg_wait_time_mins: number;
  current_wait_mins: number;
  predicted_wait_mins: number;
  wait_trend_risk: string;
  bottleneck_dept: string;
  bottleneck_current_queue: number;
  bottleneck_predicted_queue: number;
  bottleneck_prediction_mins: number;
  bottleneck_risk: string;
  recommendations_active_count: number;
  department_stats: Array<{
    dept_id: number;
    dept_name: string;
    dept_code: string;
    dept_type: string;
    active_queue_count: number;
    total_capacity: number;
    active_staff: number;
    avg_wait_mins: number;
    congestion_risk: string;
    utilization_pct: number;
  }>;
}

export interface WebSocketEvent {
  type: 'CONNECT_ACK' | 'QUEUE_UPDATE' | 'QUEUE_UPDATED' | 'NOTIFICATION_CREATED' | 'NOTIFY_PATIENT' | 'BOTTLENECK_ALERT' | 'EMERGENCY_BROADCAST';
  message?: string;
  title?: string;
  token_id?: number;
  patient_name?: string;
  location?: string;
  triage_reason?: string;
  stage?: string;
  new_lab?: string;
  patient_id?: number;
  notification?: NotificationItem;
}

export interface NotificationItem {
  id: number;
  patient_id: number;
  type: 'APPOINTMENT_CONFIRMED' | 'QUEUE_APPROACHING' | 'TOKEN_CALLED' | 'DELAY' | 'EMERGENCY';
  message: string;
  status: string;
  created_at: string;
}
