import type {
  User,
  Company,
  Plant,
  MachineType,
  Machine,
  TelemetryRecord,
  Prediction,
  Alert,
  MaintenanceWorkOrder,
  DeadlineRevision,
  NotificationItem,
  ModelMetadata,
  DashboardSummary,
  MachineRiskSummary,
  PaginatedResponse,
} from '../types';

const BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

class ApiError extends Error {
  status: number;
  code: string;
  details?: any;

  constructor(message: string, status: number, code: string, details?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('yantraastra_token');
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...(options.headers as Record<string, string>),
  };

  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (res.status === 401) {
    // If unauthorized, clear invalid session token
    if (!endpoint.includes('/auth/login')) {
      localStorage.removeItem('yantraastra_token');
      localStorage.removeItem('yantraastra_user');
      window.dispatchEvent(new Event('yantraastra-auth-expired'));
    }
  }

  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    const errorPayload = data?.error || {};
    throw new ApiError(
      errorPayload.message || data?.message || 'An unexpected server error occurred',
      res.status,
      errorPayload.code || 'UNKNOWN_ERROR',
      errorPayload.details
    );
  }

  if (data && data.pagination && data.total === undefined) {
    data.total = data.pagination.total_items;
  }
  return data as T;
}

export const api = {
  // Auth
  auth: {
    login: (credentials: { email: string; password: string }) =>
      request<{ token: string; user: User }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify(credentials),
      }),
    register: (payload: {
      company_id?: number;
      company_name?: string;
      plant_name?: string;
      email: string;
      password: string;
      full_name: string;
      role?: string;
      seed_starter_data?: boolean;
      plant_ids?: number[];
    }) =>
      request<{ token?: string; user: User; message?: string; company?: Company; plant?: Plant }>('/auth/register', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    me: () => request<{ user: User }>('/auth/me'),
    updateProfile: (data: Partial<User>) =>
      request<{ user: User; message: string }>('/auth/me', {
        method: 'PATCH',
        body: JSON.stringify(data),
      }),
    listUsers: () => request<{ users: User[] }>('/auth/users'),
  },

  // Health
  health: () => request<{ status: string; service: string }>('/health'),

  // Dashboard
  dashboard: {
    getSummary: () => request<DashboardSummary>('/dashboard/summary'),
    getMachines: (params: { plant_id?: number; risk_state?: string; status?: string; page?: number; page_size?: number } = {}) => {
      const q = new URLSearchParams();
      if (params.plant_id) q.set('plant_id', String(params.plant_id));
      if (params.risk_state) q.set('risk_state', params.risk_state);
      if (params.status) q.set('status', params.status);
      if (params.page) q.set('page', String(params.page));
      if (params.page_size) q.set('page_size', String(params.page_size));
      return request<PaginatedResponse<MachineRiskSummary>>(`/dashboard/machines?${q.toString()}`);
    },
  },

  // Machines
  machines: {
    list: (params: { plant_id?: number; machine_type_id?: number; status?: string; risk_state?: string; page?: number; page_size?: number } = {}) => {
      const q = new URLSearchParams();
      if (params.plant_id) q.set('plant_id', String(params.plant_id));
      if (params.machine_type_id) q.set('machine_type_id', String(params.machine_type_id));
      if (params.status) q.set('status', params.status);
      if (params.risk_state) q.set('risk_state', params.risk_state);
      if (params.page) q.set('page', String(params.page));
      if (params.page_size) q.set('page_size', String(params.page_size));
      return request<PaginatedResponse<Machine>>(`/machines?${q.toString()}`);
    },
    get: (machineId: string) => request<{ machine: Machine }>(`/machines/${machineId}`),
    create: (data: Partial<Machine>) =>
      request<{ machine: Machine }>('/machines', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (machineId: string, data: Partial<Machine>) =>
      request<{ machine: Machine }>(`/machines/${machineId}`, {
        method: 'PATCH',
        body: JSON.stringify(data),
      }),
    delete: (machineId: string) =>
      request<{ message: string }>(`/machines/${machineId}`, {
        method: 'DELETE',
      }),
    getDeadlines: (machineId: string, page = 1, page_size = 20) =>
      request<PaginatedResponse<DeadlineRevision>>(`/machines/${machineId}/deadlines?page=${page}&page_size=${page_size}`),
    getConfig: (machineId: string, unit = 'hours') =>
      request<{ override_config: any; effective_config: any }>(`/machines/${machineId}/maintenance-config?unit=${unit}`),
    updateConfig: (machineId: string, config: any) =>
      request<{ config: any }>(`/machines/${machineId}/maintenance-config`, {
        method: 'PUT',
        body: JSON.stringify(config),
      }),
    downloadPdfReport: async (machineId: string, predictionId?: number) => {
      const token = localStorage.getItem('yantraastra_token');
      const q = predictionId ? `?prediction_id=${predictionId}` : '';
      const res = await fetch(`${BASE_URL}/machines/${encodeURIComponent(machineId)}/report/pdf${q}`, {
        method: 'GET',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new ApiError(
          err?.error?.message || 'Failed to generate PDF report.',
          res.status,
          err?.error?.code || 'PDF_ERROR'
        );
      }
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `YantraAstra_${machineId}${predictionId ? `_pred_${predictionId}` : ''}_Report.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    },
  },

  // Telemetry
  telemetry: {
    getMachineTelemetry: (machineId: string, page = 1, page_size = 50) =>
      request<PaginatedResponse<TelemetryRecord>>(`/machines/${machineId}/telemetry?page=${page}&page_size=${page_size}`),
    ingestSingle: (machineId: string, data: Record<string, any>) =>
      request<{ telemetry: TelemetryRecord }>(`/machines/${machineId}/telemetry`, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    bulkUploadCsv: (csvContent: string, defaultMachineId?: string, plantId?: number, plantName?: string) => {
      const q = new URLSearchParams();
      if (defaultMachineId) q.set('machine_id', defaultMachineId);
      if (plantId) q.set('plant_id', String(plantId));
      if (plantName) q.set('plant_name', plantName);
      const qs = q.toString() ? `?${q.toString()}` : '';
      return request<{ ingested_count: number; errors_count: number; errors: any[] }>(`/telemetry/bulk${qs}`, {
        method: 'POST',
        headers: { 'Content-Type': 'text/csv' },
        body: csvContent,
      });
    },
  },

  // ML Predictions
  predictions: {
    run: (machineId: string, payload: Record<string, any>) =>
      request<Prediction>(`/machines/${machineId}/predict`, {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    getMachinePredictions: (machineId: string, page = 1, page_size = 20, alertState?: string) => {
      const q = new URLSearchParams({ page: String(page), page_size: String(page_size) });
      if (alertState) q.set('alert_state', alertState);
      return request<PaginatedResponse<Prediction>>(`/machines/${machineId}/predictions?${q.toString()}`);
    },
    getDetail: (predictionId: number) =>
      request<{ prediction: Prediction }>(`/predictions/${predictionId}`),
  },

  // Alerts
  alerts: {
    list: (params: { machine_id?: string; alert_state?: string; status?: string; severity?: string; page?: number; page_size?: number } = {}) => {
      const q = new URLSearchParams();
      if (params.machine_id) q.set('machine_id', params.machine_id);
      if (params.alert_state) q.set('alert_state', params.alert_state);
      if (params.status) q.set('status', params.status);
      if (params.severity) q.set('severity', params.severity);
      if (params.page) q.set('page', String(params.page));
      if (params.page_size) q.set('page_size', String(params.page_size));
      return request<PaginatedResponse<Alert>>(`/alerts?${q.toString()}`);
    },
    get: (id: number) => request<{ alert: Alert }>(`/alerts/${id}`),
    acknowledge: (id: number) =>
      request<{ alert: Alert }>(`/alerts/${id}/acknowledge`, { method: 'PATCH' }),
    resolve: (id: number) =>
      request<{ alert: Alert }>(`/alerts/${id}/resolve`, { method: 'PATCH' }),
  },

  // Maintenance Work Orders
  maintenance: {
    list: (params: { machine_id?: string; status?: string; page?: number; page_size?: number } = {}) => {
      const q = new URLSearchParams();
      if (params.machine_id) q.set('machine_id', params.machine_id);
      if (params.status) q.set('status', params.status);
      if (params.page) q.set('page', String(params.page));
      if (params.page_size) q.set('page_size', String(params.page_size));
      return request<PaginatedResponse<MaintenanceWorkOrder>>(`/maintenance?${q.toString()}`);
    },
    get: (id: string) => request<{ work_order: MaintenanceWorkOrder }>(`/maintenance/${id}`),
    create: (data: { machine_id: string; title: string; description?: string; predicted_deadline?: number; deadline_unit?: string; scheduled_start?: string; technician?: string; notes?: string }) =>
      request<{ work_order: MaintenanceWorkOrder }>('/maintenance', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (id: string, data: Partial<MaintenanceWorkOrder>) =>
      request<{ work_order: MaintenanceWorkOrder }>(`/maintenance/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(data),
      }),
  },

  // Model Registry
  models: {
    list: () => request<{ models: ModelMetadata[] }>('/models'),
    get: (modelId: string) => request<{ model: ModelMetadata }>(`/models/${modelId}`),
  },

  // Companies & Plants
  companies: {
    list: (page = 1, page_size = 20) => request<PaginatedResponse<Company>>(`/companies?page=${page}&page_size=${page_size}`),
    get: (id: number) => request<{ company: Company }>(`/companies/${id}`),
    create: (name: string) => request<{ company: Company }>('/companies', { method: 'POST', body: JSON.stringify({ name }) }),
    getPlants: (companyId: number) => request<{ plants: Plant[] }>(`/companies/${companyId}/plants`),
  },
  plants: {
    list: (page = 1, page_size = 20) => request<PaginatedResponse<Plant>>(`/plants?page=${page}&page_size=${page_size}`),
    get: (id: number) => request<{ plant: Plant }>(`/plants/${id}`),
    create: (data: { company_id: number; name: string; location?: string }) =>
      request<{ plant: Plant }>('/plants', { method: 'POST', body: JSON.stringify(data) }),
  },
  machineTypes: {
    list: () => request<{ machine_types: MachineType[] }>('/machine-types'),
    get: (id: number) => request<{ machine_type: MachineType }>(`/machine-types/${id}`),
    create: (data: Partial<MachineType>) =>
      request<{ machine_type: MachineType }>('/machine-types', { method: 'POST', body: JSON.stringify(data) }),
  },

  // Notifications
  notifications: {
    list: (page = 1, page_size = 20, is_read?: boolean) => {
      const q = new URLSearchParams({ page: String(page), page_size: String(page_size) });
      if (is_read !== undefined) q.set('is_read', String(is_read));
      return request<PaginatedResponse<NotificationItem>>(`/notifications?${q.toString()}`);
    },
    getProviderStatus: () =>
      request<{ providers: Record<string, { status: string; configured: boolean; label: string; details: string; host?: string; port?: number; from_address?: string; from_number?: string }> }>('/notifications/provider-status'),
    getUnreadCount: () => request<{ unread_count: number }>('/notifications/unread-count'),
    markAsRead: (id: number) =>
      request<{ notification: NotificationItem; message: string }>(`/notifications/${id}/read`, { method: 'PATCH' }),
    markAllRead: () =>
      request<{ updated_count: number; message: string }>('/notifications/mark-all-read', { method: 'POST' }),
    sendTest: (data: { channels: string[]; message?: string; recipient_email?: string; recipient_phone?: string }) =>
      request<{ channels_tested: string[]; results: Array<{ channel: string; state: string; error_message?: string; notification?: NotificationItem }>; message: string }>('/notifications/test', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    create: (data: { channel: string; recipient: string; message: string; alert_id?: number; user_id?: number }) =>
      request<{ notification: NotificationItem; message: string }>('/notifications', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  },
};
