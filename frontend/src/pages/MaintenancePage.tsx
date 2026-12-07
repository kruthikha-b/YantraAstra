import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import {
  Wrench,
  Clock,
  CheckCircle2,
  AlertTriangle,
  Plus,
  RefreshCw,
  Search,
  ChevronLeft,
  ChevronRight,
  X,
} from 'lucide-react';
import type { MaintenanceWorkOrder, Machine, DashboardSummary } from '../types';

export const MaintenancePage: React.FC = () => {
  const navigate = useNavigate();

  const [orders, setOrders] = useState<MaintenanceWorkOrder[]>([]);
  const [machines, setMachines] = useState<Machine[]>([]);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [page, setPage] = useState<number>(1);
  const [pageSize] = useState<number>(10);

  // Filters
  const [filterStatus, setFilterStatus] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState<string>('');

  // Create Modal
  const [showCreateModal, setShowCreateModal] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [form, setForm] = useState({
    machine_id: '',
    title: '',
    description: '',
    technician: '',
    notes: '',
  });

  const fetchOrders = async () => {
    setLoading(true);
    try {
      const statusVal = filterStatus !== 'ALL' ? filterStatus : undefined;
      const [res, sumRes] = await Promise.all([
        api.maintenance.list({
          status: statusVal,
          page,
          page_size: pageSize,
        }),
        api.dashboard.getSummary(),
      ]);
      setOrders(res.items || []);
      setTotalCount(res.total || 0);
      setSummary(sumRes);
    } catch (err) {
      console.warn('Failed to load maintenance work orders:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOrders();
  }, [filterStatus, page, pageSize]);

  useEffect(() => {
    api.machines.list({ page: 1, page_size: 100 })
      .then((res) => setMachines(res.items || []))
      .catch(() => {});
  }, []);

  const handleUpdateStatus = async (orderId: string | number, newStatus: string) => {
    try {
      await api.maintenance.update(String(orderId), { status: newStatus as any });
      fetchOrders();
    } catch (err: any) {
      alert(`Status update failed: ${err?.message}`);
    }
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.machine_id || !form.title) return;
    setSubmitting(true);
    try {
      await api.maintenance.create({
        machine_id: form.machine_id,
        title: form.title,
        description: form.description,
        technician: form.technician,
        notes: form.notes,
      });
      setShowCreateModal(false);
      setForm({ machine_id: '', title: '', description: '', technician: '', notes: '' });
      fetchOrders();
    } catch (err: any) {
      alert(`Failed to create work order: ${err?.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  const scheduledCount = summary?.work_orders_summary?.scheduled ?? orders.filter((o) => o.status === 'SCHEDULED').length;
  const inProgressCount = summary?.work_orders_summary?.in_progress ?? orders.filter((o) => o.status === 'IN_PROGRESS').length;
  const completedCount = summary?.work_orders_summary?.completed ?? orders.filter((o) => o.status === 'COMPLETED').length;
  const overdueCount = summary?.work_orders_summary?.overdue ?? orders.filter((o) => o.status === 'OVERDUE').length;

  const filteredOrders = orders.filter((o) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      o.title.toLowerCase().includes(q) ||
      o.work_order_id.toLowerCase().includes(q) ||
      o.machine_id.toLowerCase().includes(q) ||
      (o.machine_name && o.machine_name.toLowerCase().includes(q)) ||
      (o.technician && o.technician.toLowerCase().includes(q))
    );
  });

  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Maintenance Center
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Dispatch, track, and complete adaptive maintenance work orders within safe intervention windows
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={fetchOrders}
            className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-all shadow-md shadow-blue-600/20"
          >
            <Plus className="w-4 h-4" />
            Create Work Order
          </button>
        </div>
      </div>

      {/* 4 KPIs */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-500/10 text-blue-500 flex items-center justify-center shrink-0">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-bold text-slate-400">Scheduled</span>
            <span className="text-xl font-bold font-mono text-slate-900 dark:text-white block">
              {scheduledCount}
            </span>
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-amber-500/10 text-amber-500 flex items-center justify-center shrink-0">
            <Wrench className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-bold text-slate-400">In Progress</span>
            <span className="text-xl font-bold font-mono text-slate-900 dark:text-white block">
              {inProgressCount}
            </span>
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-500/10 text-emerald-500 flex items-center justify-center shrink-0">
            <CheckCircle2 className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-bold text-slate-400">Completed</span>
            <span className="text-xl font-bold font-mono text-slate-900 dark:text-white block">
              {completedCount}
            </span>
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-red-500/10 text-red-500 flex items-center justify-center shrink-0">
            <AlertTriangle className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-bold text-slate-400">Overdue</span>
            <span className="text-xl font-bold font-mono text-slate-900 dark:text-white block">
              {overdueCount}
            </span>
          </div>
        </div>
      </div>

      {/* FILTER BAR */}
      <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-wrap items-center gap-3">
        <div className="w-full sm:w-auto flex-1 min-w-[140px]">
          <select
            value={filterStatus}
            onChange={(e) => {
              setFilterStatus(e.target.value);
              setPage(1);
            }}
            className="w-full text-xs font-medium px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:ring-2 focus:ring-blue-500"
          >
            <option value="ALL">All Statuses</option>
            <option value="SCHEDULED">Scheduled</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="COMPLETED">Completed</option>
            <option value="OVERDUE">Overdue</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
        </div>

        <div className="w-full md:w-72 relative">
          <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search order ID, machine, technician..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 placeholder-slate-400 focus:ring-2 focus:ring-blue-500"
          />
        </div>
      </div>

      {/* WORK ORDERS TABLE */}
      <div className="rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-20 flex flex-col items-center justify-center gap-3">
            <RefreshCw className="w-8 h-8 text-blue-500 animate-spin" />
            <p className="text-sm text-slate-500 dark:text-slate-400">Loading work orders...</p>
          </div>
        ) : filteredOrders.length === 0 ? (
          <div className="py-16 text-center text-xs text-slate-500 dark:text-slate-400">
            No maintenance work orders found. Create one to begin tracking interventions.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/40 text-slate-500 dark:text-slate-400 font-semibold tracking-wider uppercase">
                  <th className="py-3.5 px-4 whitespace-nowrap">Work Order ID</th>
                  <th className="py-3.5 px-4 whitespace-nowrap">Machine</th>
                  <th className="py-3.5 px-4">Title & Task Details</th>
                  <th className="py-3.5 px-4 whitespace-nowrap">Target Window</th>
                  <th className="py-3.5 px-4 whitespace-nowrap">Status</th>
                  <th className="py-3.5 px-4 whitespace-nowrap">Technician</th>
                  <th className="py-3.5 px-4 whitespace-nowrap">Created</th>
                  <th className="py-3.5 px-4 text-right whitespace-nowrap">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                {filteredOrders.map((o) => (
                  <tr key={o.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40 align-top">
                    <td className="py-4 px-4 font-mono font-semibold text-slate-700 dark:text-slate-300 whitespace-nowrap">
                      {o.work_order_id || `#${o.id}`}
                    </td>

                    <td className="py-4 px-4 whitespace-nowrap">
                      <button
                        onClick={() => navigate(`/machines/${o.machine_id}`)}
                        className="text-left group"
                      >
                        <span className="font-semibold text-slate-900 dark:text-white group-hover:text-blue-500 block">
                          {o.machine_name || o.machine_id}
                        </span>
                        <span className="font-mono text-[11px] text-slate-400 block">
                          {o.machine_id}
                        </span>
                        {o.machine_type_name && (
                          <span className="text-[10px] text-slate-400 block">
                            {o.machine_type_name}
                          </span>
                        )}
                      </button>
                    </td>

                    <td className="py-4 px-4 min-w-[220px] max-w-md">
                      <span className="font-semibold text-slate-900 dark:text-white block">
                        {o.title}
                      </span>
                      {o.description && (
                        <span className="text-[11px] text-slate-500 dark:text-slate-400 font-normal line-clamp-2 mt-0.5">
                          {o.description}
                        </span>
                      )}
                    </td>

                    <td className="py-4 px-4 font-mono whitespace-nowrap text-slate-700 dark:text-slate-300">
                      {o.predicted_deadline != null
                        ? `${o.predicted_deadline} ${o.deadline_unit || ''}`.trim()
                        : '—'}
                    </td>

                    <td className="py-4 px-4 whitespace-nowrap">
                      <StatusBadge status={o.status} />
                    </td>

                    <td className="py-4 px-4 text-slate-600 dark:text-slate-300 whitespace-nowrap">
                      {o.technician || 'Unassigned'}
                    </td>

                    <td className="py-4 px-4 text-slate-400 text-[11px] whitespace-nowrap">
                      {o.created_at
                        ? new Date(o.created_at).toLocaleString([], {
                            month: 'short',
                            day: 'numeric',
                            hour: '2-digit',
                            minute: '2-digit',
                          })
                        : '—'}
                    </td>

                    <td className="py-4 px-4 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        {(o.status === 'SCHEDULED' || o.status === 'OVERDUE') && (
                          <>
                            <button
                              onClick={() => handleUpdateStatus(o.work_order_id || o.id, 'IN_PROGRESS')}
                              className="px-2.5 py-1 rounded-lg bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 font-medium hover:bg-blue-100 transition-colors text-[11px]"
                            >
                              Start Work
                            </button>
                            <button
                              onClick={() => handleUpdateStatus(o.work_order_id || o.id, 'CANCELLED')}
                              className="px-2 py-1 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-500 hover:text-rose-500 font-medium transition-colors text-[11px]"
                            >
                              Cancel
                            </button>
                          </>
                        )}
                        {o.status === 'IN_PROGRESS' && (
                          <>
                            <button
                              onClick={() => handleUpdateStatus(o.work_order_id || o.id, 'COMPLETED')}
                              className="px-2.5 py-1 rounded-lg bg-emerald-50 dark:bg-emerald-900/30 text-emerald-600 dark:text-emerald-400 font-medium hover:bg-emerald-100 transition-colors text-[11px]"
                            >
                              Complete
                            </button>
                            <button
                              onClick={() => handleUpdateStatus(o.work_order_id || o.id, 'CANCELLED')}
                              className="px-2 py-1 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-500 hover:text-rose-500 font-medium transition-colors text-[11px]"
                            >
                              Cancel
                            </button>
                          </>
                        )}
                        {(o.status === 'COMPLETED' || o.status === 'CANCELLED') && (
                          <button
                            onClick={() => navigate(`/machines/${o.machine_id}`)}
                            className="px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-500 hover:text-blue-500 font-medium transition-colors text-[11px]"
                          >
                            View Asset
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        <div className="p-4 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
          <div>
            Showing <span className="font-semibold text-slate-700 dark:text-slate-200">{filteredOrders.length}</span> of{' '}
            <span className="font-semibold text-slate-700 dark:text-slate-200">{totalCount}</span> work orders
          </div>

          <div className="flex items-center gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 disabled:opacity-40"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <span className="font-semibold">{page} / {totalPages}</span>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 disabled:opacity-40"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* CREATE WORK ORDER MODAL */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in">
          <div className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Plus className="w-4 h-4 text-blue-500" />
                Dispatch New Maintenance Order
              </h3>
              <button
                onClick={() => setShowCreateModal(false)}
                className="p-1 text-slate-400 hover:text-slate-600 dark:hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateSubmit} className="mt-4 space-y-3 text-xs">
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Machine Asset *
                </label>
                {machines.length > 0 ? (
                  <select
                    required
                    value={form.machine_id}
                    onChange={(e) => setForm({ ...form, machine_id: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="">Select Machine</option>
                    {machines.map((m) => (
                      <option key={m.machine_id} value={m.machine_id}>
                        {m.name} ({m.machine_id})
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    required
                    placeholder="e.g. CNC-MILL-002"
                    value={form.machine_id}
                    onChange={(e) => setForm({ ...form, machine_id: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                  />
                )}
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Work Order Title *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Bearing Replacement & Spindle Calibration"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Assigned Technician
                </label>
                <input
                  type="text"
                  placeholder="e.g. Senior Tech Sarah"
                  value={form.technician}
                  onChange={(e) => setForm({ ...form, technician: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Detailed Description
                </label>
                <textarea
                  rows={3}
                  placeholder="Operational context and parts needed..."
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="pt-3 flex items-center justify-end gap-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold shadow-md shadow-blue-600/20 disabled:opacity-50"
                >
                  {submitting ? 'Dispatching...' : 'Dispatch Order'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
