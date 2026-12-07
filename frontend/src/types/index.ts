export type Role = 'ADMIN' | 'PLANT_MANAGER' | 'MAINTENANCE_ENGINEER' | 'VIEWER';

export interface NotificationPreferences {
  channels?: {
    in_app?: boolean;
  };
  events?: {
    critical_risk?: boolean;
    maintenance_approaching?: boolean;
    maintenance_exceeded?: boolean;
    new_work_order?: boolean;
    alert_escalation?: boolean;
  };
}

export interface User {
  id: number;
  company_id: number;
  email: string;
  full_name: string;
  phone_number?: string | null;
  notification_preferences?: NotificationPreferences | null;
  role: Role;
  is_active: boolean;
  assigned_plant_ids?: number[];
  created_at?: string;
}

export interface Company {
  id: number;
  name: string;
  created_at?: string;
  plants_count?: number;
}

export interface Plant {
  id: number;
  company_id: number;
  name: string;
  location?: string;
  machines_count?: number;
  company?: Company;
  created_at?: string;
}

export interface MachineDanger {
  code: string;
  title: string;
  severity: string;
  detail: string;
}

export interface MachineSafeLimit {
  parameter: string;
  safe_range: string;
}

export interface MachineGuidance {
  category: string;
  display_name: string;
  category_label: string;
  description: string;
  urgency: string;
  dangers: MachineDanger[];
  safe_limits: MachineSafeLimit[];
  recommended_actions: string[];
  sensor_triggered_actions: string[];
}

export interface MachineType {
  id: number;
  name: string;
  description?: string;
  schema_config?: Record<string, any>;
  default_maintenance_duration: number;
  default_safety_buffer: number;
  default_yellow_threshold: number;
  default_orange_threshold: number;
  default_red_threshold: number;
  default_unit: 'hours' | 'cycles';
  machines_count?: number;
  guidance?: MachineGuidance;
  created_at?: string;
}

export type MachineStatus = 'ACTIVE' | 'MAINTENANCE' | 'OFFLINE' | 'DECOMMISSIONED';
export type RiskState = 'GREEN' | 'YELLOW' | 'ORANGE' | 'RED' | 'OVERDUE';

export interface Machine {
  id: number;
  machine_id: string; // persistent physical asset identifier
  name: string;
  machine_type_id: number;
  machine_type_name?: string;
  machine_type?: MachineType;
  plant_id: number;
  plant_name?: string;
  plant?: Plant;
  manufacturer?: string;
  model?: string;
  serial_number?: string;
  description?: string;
  installation_date?: string;
  operational_status: MachineStatus;
  status?: MachineStatus; // helper alias
  risk_state: RiskState;
  current_risk_state?: RiskState; // helper alias
  latest_prediction?: Prediction;
  failure_probability?: number | null;
  rul_value?: number | null;
  rul_unit?: string | null;
  latest_safe_start?: number | null;
  latest_safe_start_unit?: string | null;
  guidance?: MachineGuidance;
  created_at: string;
}

export interface TelemetryRecord {
  id: number;
  machine_id: string;
  source_record_id?: string;
  source_id_type?: string;
  timestamp: string | number;
  raw_data?: Record<string, any>;
  sensor_data?: Record<string, any>;
  engineered_features?: Record<string, any>;
  created_at?: string;
}

export interface SHAPFeature {
  feature: string;
  feature_name?: string;
  attribution?: number;
  shap_contribution?: number;
  value?: number;
  feature_value?: number;
  direction?: 'INCREASES_FAILURE_RISK' | 'DECREASES_FAILURE_RISK';
}

export interface PredictionExplanation {
  method?: string;
  base_value?: number;
  top_features?: SHAPFeature[];
  summary?: string;
  summary_text?: string;
}

export interface HorizonPrediction {
  id?: number;
  horizon_value: number | null;
  horizon_unit: string | null;
  horizon_type: 'RUL_HOURS' | 'RUL_CYCLES' | 'NOT_SUPPORTED';
  latest_safe_start: number | null;
  latest_safe_start_unit?: string | null;
  safe_window_remaining?: number | null;
  is_overdue?: boolean;
}

export interface Prediction {
  id?: number;
  prediction_id?: number;
  machine_id: string;
  source_record_id?: string | null;
  source_id_type?: string | null;
  failure_probability_raw?: number;
  failure_probability_calibrated?: number;
  calibrated_probability?: number; // helper alias
  is_failure_predicted?: boolean;
  alert_state?: RiskState;
  prediction_state?: RiskState;
  status_summary?: string;
  timestamp?: number;
  created_at?: string;
  model_name?: string;
  model_version?: string;
  horizon?: HorizonPrediction | null;
  horizon_value?: number | null;
  horizon_unit?: string | null;
  horizon_type?: 'RUL_HOURS' | 'RUL_CYCLES' | 'NOT_SUPPORTED';
  latest_safe_start?: number | null;
  latest_safe_start_unit?: string | null;
  safe_window_remaining?: number | null;
  explanation?: PredictionExplanation | null;
  shap_explanation?: PredictionExplanation | null;
  shap_values?: Record<string, number> | SHAPFeature[];
}

export type AlertSeverity = 'INFO' | 'WARNING' | 'CRITICAL' | 'EMERGENCY';
export type AlertStatus = 'ACTIVE' | 'ACKNOWLEDGED' | 'RESOLVED' | 'OPEN';

export interface Alert {
  id: number;
  machine_id: string;
  machine_name?: string | null;
  machine_type_name?: string | null;
  plant_name?: string | null;
  machine?: {
    machine_id: string;
    name?: string;
    machine_type_name?: string;
    plant_name?: string;
  };
  title?: string;
  plain_summary?: string;
  recommended_action?: string;
  prediction_id?: number;
  alert_state: RiskState;
  previous_state?: RiskState;
  severity: AlertSeverity;
  safe_window_remaining?: number | null;
  calibrated_risk?: number;
  unit?: string | null;
  delivery_channels?: string[];
  message: string;
  status: AlertStatus;
  acknowledged_at?: string;
  resolved_at?: string;
  created_at: string;
}

export type WorkOrderStatus = 'SCHEDULED' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED' | 'OVERDUE';

export interface MaintenanceWorkOrder {
  id: number | string;
  work_order_id: string;
  machine_id: string;
  machine_name?: string | null;
  machine_type_name?: string | null;
  plant_name?: string | null;
  machine?: Machine;
  title: string;
  description?: string;
  predicted_deadline?: number | null;
  deadline_unit?: string | null;
  status: WorkOrderStatus;
  scheduled_start?: string;
  actual_start?: string;
  actual_completion?: string;
  actual_duration?: number;
  technician?: string;
  notes?: string;
  created_at?: string;
}

export interface DeadlineRevision {
  id: number;
  machine_id: string;
  old_deadline?: number | null;
  new_deadline?: number | null;
  revision_delta?: number | null;
  deadline_unit?: string | null;
  revision_number?: number;
  safety_buffer_applied?: number;
  latest_safe_start?: number;
  trend?: 'INITIAL' | 'STABLE' | 'ACCELERATING' | 'DECELERATING' | string;
  reason?: string;
  timestamp: number;
  created_at?: string;
}

export interface NotificationItem {
  id: number;
  channel: 'IN_APP' | 'EMAIL' | 'SMS' | string;
  state?: 'PENDING' | 'SENT' | 'DELIVERED' | 'FAILED' | string;
  status?: string;
  title?: string;
  recipient?: string;
  message: string;
  event_type?: string;
  alert_id?: number;
  user_id?: number;
  is_read?: boolean;
  error_message?: string | null;
  created_at: string;
  sent_at?: string | null;
  read_at?: string | null;
}

export interface ModelMetadata {
  model_id?: string;
  name?: string;
  model_name?: string;
  version?: string;
  task_type?: string;
  model_type?: string;
  target?: string;
  target_type?: string;
  target_unit?: string;
  dataset?: string;
  description?: string;
  status?: string;
  evaluation_metrics?: Record<string, number>;
  metrics?: Record<string, number>;
  feature_names?: string[];
  notes?: string;
}

export interface DashboardSummary {
  total_machines: number;
  healthy_machines?: number;
  warning_machines?: number;
  critical_machines?: number;
  overdue_machines?: number;
  risk_distribution?: {
    green: number;
    yellow: number;
    orange: number;
    red: number;
    overdue: number;
  };
  machines_requiring_attention: number;
  active_maintenance_work_orders: number;
  active_alerts_count: number;
  work_orders_summary?: {
    scheduled: number;
    in_progress: number;
    completed: number;
    overdue: number;
  };
}

export interface MachineRiskSummary {
  id: number;
  machine_id: string;
  name: string;
  machine_type?: string;
  plant?: string;
  operational_status: MachineStatus;
  risk_state: RiskState;
  latest_prediction?: {
    failure_probability_calibrated?: number;
    calibrated_probability?: number;
    status_summary?: string;
    horizon?: HorizonPrediction;
    timestamp?: number;
  };
}

export interface Pagination {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  pagination: Pagination;
  total?: number;
}
