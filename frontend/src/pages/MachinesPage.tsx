import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { api } from '../api/client';
import { usePlant } from '../contexts/PlantContext';
import { StatusBadge } from '../components/StatusBadge';
import { RiskBadge } from '../components/RiskBadge';
import {
  Cpu,
  Search,
  Plus,
  Upload,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  X,
  FileSpreadsheet,
  FileDown,
} from 'lucide-react';
import type { Machine, MachineType } from '../types';

export const MachinesPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { plants, selectedPlantId, refreshPlants } = usePlant();

  // State
  const [machines, setMachines] = useState<Machine[]>([]);
  const [machineTypes, setMachineTypes] = useState<MachineType[]>([]);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [page, setPage] = useState<number>(1);
  const [pageSize, setPageSize] = useState<number>(10);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);

  // Filters
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [filterPlant, setFilterPlant] = useState<string>(selectedPlantId ? String(selectedPlantId) : 'ALL');
  const [filterType, setFilterType] = useState<string>('ALL');
  const [filterStatus, setFilterStatus] = useState<string>('ALL');
  const [filterRisk, setFilterRisk] = useState<string>('ALL');

  // Modals
  const [showAddModal, setShowAddModal] = useState<boolean>(false);
  const [showBulkModal, setShowBulkModal] = useState<boolean>(false);
  const [addForm, setAddForm] = useState({
    name: '',
    machine_id: '',
    machine_type_id: '',
    plant_id: selectedPlantId ? String(selectedPlantId) : '',
    serial_number: '',
    manufacturer: '',
    model: '',
    description: '',
  });
  const [initBaseline, setInitBaseline] = useState<boolean>(true);
  const [formError, setFormError] = useState<string | null>(null);
  const [formSubmitting, setFormSubmitting] = useState<boolean>(false);

  // Bulk Upload State
  const [bulkCsvText, setBulkCsvText] = useState<string>('');
  const [bulkPlantId, setBulkPlantId] = useState<string>(selectedPlantId ? String(selectedPlantId) : '');
  const [bulkPlantName, setBulkPlantName] = useState<string>('Primary Production Facility');
  const [bulkStatus, setBulkStatus] = useState<{ count?: number; errors?: any[]; message?: string } | null>(null);
  const [bulkSubmitting, setBulkSubmitting] = useState<boolean>(false);

  // Sync selectedPlant from context
  useEffect(() => {
    if (selectedPlantId) {
      setFilterPlant(String(selectedPlantId));
      setBulkPlantId(String(selectedPlantId));
      setAddForm((prev) => ({ ...prev, plant_id: prev.plant_id || String(selectedPlantId) }));
    } else {
      setFilterPlant('ALL');
    }
  }, [selectedPlantId]);

  // Open Add or Bulk Upload modal if action query param is present
  useEffect(() => {
    const action = searchParams.get('action');
    if (action === 'add') {
      setShowAddModal(true);
    } else if (action === 'upload') {
      setShowBulkModal(true);
    }
  }, [searchParams]);

  // Load Machine Types
  useEffect(() => {
    api.machineTypes.list()
      .then((res) => setMachineTypes(res.machine_types || []))
      .catch((err) => console.warn('Failed to load machine types', err));
  }, []);

  // Fetch Machines
  const fetchMachines = async () => {
    setLoading(true);
    try {
      const plantIdNum = filterPlant !== 'ALL' ? Number(filterPlant) : undefined;
      const typeIdNum = filterType !== 'ALL' ? Number(filterType) : undefined;
      const statusVal = filterStatus !== 'ALL' ? filterStatus : undefined;
      const riskVal = filterRisk !== 'ALL' ? filterRisk : undefined;

      const res = await api.machines.list({
        plant_id: plantIdNum,
        machine_type_id: typeIdNum,
        status: statusVal,
        risk_state: riskVal,
        page,
        page_size: pageSize,
      });

      setMachines(res.items || []);
      setTotalCount(res.total || 0);
    } catch (err) {
      console.error('Error fetching machines:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchMachines();
  }, [filterPlant, filterType, filterStatus, filterRisk, page, pageSize]);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchMachines();
  };

  // Add Machine Submit
  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (!addForm.name || !addForm.machine_id) {
      setFormError('Machine Name and Persistent Machine ID are required.');
      return;
    }
    const targetPlantId = addForm.plant_id
      ? Number(addForm.plant_id)
      : plants.length > 0
      ? plants[0].id
      : null;
    if (!targetPlantId) {
      setFormError('Please create a Plant Facility first (in Plants) or use Bulk Upload CSV.');
      return;
    }
    const targetTypeId = addForm.machine_type_id
      ? Number(addForm.machine_type_id)
      : machineTypes.length > 0
      ? machineTypes[0].id
      : 1;

    setFormSubmitting(true);
    try {
      await api.machines.create({
        name: addForm.name,
        machine_id: addForm.machine_id,
        plant_id: targetPlantId,
        machine_type_id: targetTypeId,
        manufacturer: addForm.manufacturer || undefined,
        model: addForm.model || undefined,
        operational_status: 'ACTIVE',
        initialize_baseline: initBaseline,
      } as any);
      setShowAddModal(false);
      setAddForm({
        name: '',
        machine_id: '',
        machine_type_id: '',
        plant_id: selectedPlantId ? String(selectedPlantId) : '',
        serial_number: '',
        manufacturer: '',
        model: '',
        description: '',
      });
      fetchMachines();
    } catch (err: any) {
      setFormError(err?.message || 'Failed to create machine asset');
    } finally {
      setFormSubmitting(false);
    }
  };

  // Bulk Ingest CSV Submit
  const handleBulkSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bulkCsvText.trim()) return;
    setBulkSubmitting(true);
    setBulkStatus(null);
    try {
      const targetPlantId = bulkPlantId ? Number(bulkPlantId) : undefined;
      const targetPlantName = !targetPlantId && plants.length === 0 ? bulkPlantName.trim() || 'Primary Production Facility' : undefined;
      const res = await api.telemetry.bulkUploadCsv(bulkCsvText, undefined, targetPlantId, targetPlantName);
      setBulkStatus({
        count: res.ingested_count,
        errors: res.errors,
        message: `Successfully ingested ${res.ingested_count} records. ${res.errors_count ? `${res.errors_count} errors occurred.` : ''}`,
      });
      await refreshPlants();
      fetchMachines();
    } catch (err: any) {
      setBulkStatus({ message: err?.message || 'Bulk ingestion failed.' });
    } finally {
      setBulkSubmitting(false);
    }
  };

  // Filter machines locally by search query
  const filteredMachines = machines.filter((m) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      m.name.toLowerCase().includes(q) ||
      m.machine_id.toLowerCase().includes(q) ||
      (m.machine_type_name && m.machine_type_name.toLowerCase().includes(q)) ||
      (m.plant_name && m.plant_name.toLowerCase().includes(q))
    );
  });

  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));

  return (
    <div className="space-y-6">
      {/* Header matching Visual Reference Panel 5 */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Machines
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Manage and monitor all physical machine assets across facilities with real-time risk states
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-900 transition-colors"
            title="Refresh Fleet"
          >
            <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
          </button>

          <button
            onClick={() => setShowBulkModal(true)}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold transition-all shadow-sm"
          >
            <Upload className="w-4 h-4" />
            Bulk Upload
          </button>

          <button
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-all shadow-md shadow-blue-600/20"
          >
            <Plus className="w-4 h-4" />
            Add Machine
          </button>
        </div>
      </div>

      {/* FILTER BAR matching Visual Reference Panel 5 */}
      <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-wrap items-center gap-3">
        {/* Plant Select */}
        <div className="w-full sm:w-auto flex-1 min-w-[140px]">
          <select
            value={filterPlant}
            onChange={(e) => {
              setFilterPlant(e.target.value);
              setPage(1);
            }}
            className="w-full text-xs font-medium px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="ALL">All Plants</option>
            {plants.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>

        {/* Machine Type Select */}
        <div className="w-full sm:w-auto flex-1 min-w-[140px]">
          <select
            value={filterType}
            onChange={(e) => {
              setFilterType(e.target.value);
              setPage(1);
            }}
            className="w-full text-xs font-medium px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="ALL">All Machine Types</option>
            {machineTypes.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))}
          </select>
        </div>

        {/* Status Select */}
        <div className="w-full sm:w-auto flex-1 min-w-[120px]">
          <select
            value={filterStatus}
            onChange={(e) => {
              setFilterStatus(e.target.value);
              setPage(1);
            }}
            className="w-full text-xs font-medium px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="ALL">All Status</option>
            <option value="ACTIVE">Active</option>
            <option value="INACTIVE">Inactive</option>
            <option value="MAINTENANCE">Maintenance</option>
            <option value="DECOMMISSIONED">Decommissioned</option>
          </select>
        </div>

        {/* Risk State Select */}
        <div className="w-full sm:w-auto flex-1 min-w-[120px]">
          <select
            value={filterRisk}
            onChange={(e) => {
              setFilterRisk(e.target.value);
              setPage(1);
            }}
            className="w-full text-xs font-medium px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="ALL">All Risk States</option>
            <option value="GREEN">Healthy</option>
            <option value="YELLOW">Warning</option>
            <option value="ORANGE">Elevated</option>
            <option value="RED">Critical</option>
            <option value="OVERDUE">Overdue</option>
          </select>
        </div>

        {/* Search Input */}
        <div className="w-full md:w-64 relative">
          <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search machines, IDs..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
      </div>

      {/* MACHINES FLEET TABLE matching Panel 5 */}
      <div className="rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-20 flex flex-col items-center justify-center gap-3">
            <RefreshCw className="w-8 h-8 text-blue-500 animate-spin" />
            <p className="text-sm text-slate-500 dark:text-slate-400">Loading fleet machines from database...</p>
          </div>
        ) : filteredMachines.length === 0 ? (
          <div className="py-16 text-center">
            <Cpu className="w-12 h-12 text-slate-300 dark:text-slate-700 mx-auto mb-3" />
            <h3 className="text-base font-bold text-slate-800 dark:text-slate-200">
              {machines.length === 0 ? "No Equipment Registered Yet" : "No Machines Found"}
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 max-w-sm mx-auto mt-1 mb-4">
              {machines.length === 0
                ? "Your organization currently has no machinery registered. Click 'Add Machine' or 'Upload Ingestion CSV' to start monitoring equipment health."
                : "No assets match the selected filters. Clear your filters or add a new machine to monitor."}
            </p>
            {machines.length === 0 ? (
              <div className="flex items-center justify-center gap-2">
                <button
                  onClick={() => setShowAddModal(true)}
                  className="px-4 py-2 text-xs font-semibold rounded-xl bg-blue-600 hover:bg-blue-500 text-white transition-colors"
                >
                  Add First Machine
                </button>
                <button
                  onClick={() => setShowBulkModal(true)}
                  className="px-4 py-2 text-xs font-semibold rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
                >
                  Upload Telemetry CSV
                </button>
              </div>
            ) : (
              <button
                onClick={() => {
                  setFilterPlant('ALL');
                  setFilterType('ALL');
                  setFilterStatus('ALL');
                  setFilterRisk('ALL');
                  setSearchQuery('');
                }}
                className="px-4 py-2 text-xs font-semibold rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
              >
                Reset Filters
              </button>
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/40 text-slate-500 dark:text-slate-400 font-semibold tracking-wider uppercase">
                  <th className="py-3.5 px-4">Machine</th>
                  <th className="py-3.5 px-4">Machine ID</th>
                  <th className="py-3.5 px-4">Type</th>
                  <th className="py-3.5 px-4">Plant</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Risk State</th>
                  <th className="py-3.5 px-4">Failure Probability</th>
                  <th className="py-3.5 px-4">RUL / Time Horizon</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                {filteredMachines.map((m) => {
                  const prob = m.latest_prediction?.calibrated_probability || m.latest_prediction?.failure_probability_calibrated || (m as any).failure_probability;
                  const probPct = prob != null ? `${(prob * 100).toFixed(1)}%` : '—';
                  const riskState = m.risk_state || m.current_risk_state || (prob != null ? (prob >= 0.7 ? 'CRITICAL' : prob >= 0.4 ? 'WARNING' : 'HEALTHY') : 'HEALTHY');

                  const mType = (m.machine_type_name || m.machine_type?.name || '').toUpperCase();
                  const mId = m.machine_id.toUpperCase();
                  const isAi4i = mType.includes('AI4I') || mId.includes('AI4I');

                  const rawRul = (m as any).rul_value ?? m.latest_prediction?.horizon?.horizon_value;
                  const rulUnit = (m as any).rul_unit || m.latest_prediction?.horizon?.horizon_unit || '';
                  const rulDisplay = rawRul != null
                    ? `${rawRul} ${rulUnit}`.trim()
                    : isAi4i
                    ? 'RUL N/A (Physics)'
                    : 'Pending Run';

                  return (
                    <tr
                      key={m.id}
                      onClick={() => navigate(`/machines/${m.machine_id}`)}
                      className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors cursor-pointer group"
                    >
                      <td className="py-4 px-4 font-semibold text-slate-900 dark:text-white">
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-500 shrink-0">
                            <Cpu className="w-4 h-4" />
                          </div>
                          <div>
                            <span className="font-bold group-hover:text-blue-500 transition-colors">{m.name}</span>
                            {m.model && (
                              <span className="block text-[10px] text-slate-400 font-normal">{m.model}</span>
                            )}
                          </div>
                        </div>
                      </td>

                      <td className="py-4 px-4 font-mono font-medium text-slate-600 dark:text-slate-300">
                        {m.machine_id}
                      </td>

                      <td className="py-4 px-4 text-slate-600 dark:text-slate-300">
                        {m.machine_type_name || m.machine_type?.name || 'Standard Asset'}
                      </td>

                      <td className="py-4 px-4 text-slate-600 dark:text-slate-300">
                        {m.plant_name || m.plant?.name || '—'}
                      </td>

                      <td className="py-4 px-4">
                        <StatusBadge status={m.operational_status || m.status} />
                      </td>

                      <td className="py-4 px-4">
                        <RiskBadge state={riskState} size="sm" />
                      </td>

                      <td className="py-4 px-4 font-mono font-bold">
                        <span
                          className={
                            prob != null && prob >= 0.7
                              ? 'text-red-500 dark:text-red-400'
                              : prob != null && prob >= 0.4
                              ? 'text-amber-500 dark:text-amber-400'
                              : 'text-slate-700 dark:text-slate-300'
                          }
                        >
                          {probPct}
                        </span>
                      </td>

                      <td className="py-4 px-4 font-mono font-semibold">
                        <span
                          className={
                            rawRul != null
                              ? 'text-emerald-600 dark:text-emerald-400 font-bold'
                              : isAi4i
                              ? 'text-slate-400 dark:text-slate-500 text-[11px] font-sans'
                              : 'text-amber-500 dark:text-amber-400 text-[11px] font-sans'
                          }
                        >
                          {rulDisplay}
                        </span>
                      </td>

                      <td className="py-4 px-4 text-right whitespace-nowrap">
                        <div className="inline-flex items-center gap-2">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              api.machines.downloadPdfReport(m.machine_id).catch((err) => alert(err?.message || 'PDF download failed'));
                            }}
                            title="Download Machine Prediction PDF Report"
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 hover:border-emerald-500 hover:bg-emerald-50 dark:hover:bg-emerald-900/20 text-slate-600 dark:text-slate-300 hover:text-emerald-600 dark:hover:text-emerald-400 text-xs font-medium transition-colors"
                          >
                            <FileDown className="w-3.5 h-3.5" />
                            PDF
                          </button>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              navigate(`/machines/${m.machine_id}`);
                            }}
                            className="px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-900/20 text-slate-600 dark:text-slate-300 hover:text-blue-500 dark:hover:text-blue-400 text-xs font-medium transition-colors"
                          >
                            View Details
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* PAGINATION FOOTER matching Panel 5 */}
        <div className="p-4 border-t border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500 dark:text-slate-400">
          <div>
            Showing <span className="font-semibold text-slate-700 dark:text-slate-200">{filteredMachines.length}</span> of{' '}
            <span className="font-semibold text-slate-700 dark:text-slate-200">{totalCount}</span> machines
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-1.5">
              <span>Rows per page:</span>
              <select
                value={pageSize}
                onChange={(e) => {
                  setPageSize(Number(e.target.value));
                  setPage(1);
                }}
                className="px-2 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 text-xs focus:outline-none"
              >
                <option value={5}>5</option>
                <option value={10}>10</option>
                <option value={25}>25</option>
                <option value={50}>50</option>
              </select>
            </div>

            <div className="flex items-center gap-1">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
              </button>

              <span className="px-3 py-1 font-semibold text-slate-800 dark:text-slate-200">
                {page} / {totalPages}
              </span>

              <button
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              >
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* ADD MACHINE MODAL */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in">
          <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Plus className="w-5 h-5 text-blue-500" />
                Add Machine Asset
              </h3>
              <button
                onClick={() => setShowAddModal(false)}
                className="p-1.5 text-slate-400 hover:text-slate-600 dark:hover:text-white transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {formError && (
              <div className="my-4 p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-500 text-xs font-semibold">
                {formError}
              </div>
            )}

            <form onSubmit={handleAddSubmit} className="mt-4 space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Machine Name *
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. CNC-042"
                    value={addForm.name}
                    onChange={(e) => setAddForm({ ...addForm, name: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Persistent Asset ID *
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. CNC-MILL-042"
                    value={addForm.machine_id}
                    onChange={(e) => setAddForm({ ...addForm, machine_id: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Plant Facility
                  </label>
                  <select
                    value={addForm.plant_id}
                    onChange={(e) => setAddForm({ ...addForm, plant_id: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="">Select Plant</option>
                    {plants.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Machine Type
                  </label>
                  <select
                    value={addForm.machine_type_id}
                    onChange={(e) => setAddForm({ ...addForm, machine_type_id: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="">Select Type</option>
                    {machineTypes.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Manufacturer
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Fanuc / Haas"
                    value={addForm.manufacturer}
                    onChange={(e) => setAddForm({ ...addForm, manufacturer: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Model
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. VF-2"
                    value={addForm.model}
                    onChange={(e) => setAddForm({ ...addForm, model: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>

              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Description / Operational Notes
                </label>
                <textarea
                  rows={2}
                  placeholder="Optional operational details..."
                  value={addForm.description}
                  onChange={(e) => setAddForm({ ...addForm, description: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              {/* Seed Baseline Telemetry & Health Check */}
              <div className="p-3 rounded-xl bg-blue-500/10 border border-blue-500/20 text-xs flex items-start gap-2.5">
                <input
                  type="checkbox"
                  id="initBaselineCheck"
                  checked={initBaseline}
                  onChange={(e) => setInitBaseline(e.target.checked)}
                  className="mt-0.5 rounded text-blue-500 focus:ring-blue-500 bg-slate-100 dark:bg-slate-800 border-slate-300 dark:border-slate-700"
                />
                <label htmlFor="initBaselineCheck" className="text-slate-700 dark:text-slate-300 cursor-pointer select-none">
                  <span className="font-semibold text-slate-900 dark:text-white block">Seed operational telemetry & compute initial RUL</span>
                  Instantly executes domain-aware baseline ML inference to compute calibrated failure probability, SHAP analysis, and RUL horizon.
                </label>
              </div>

              <div className="pt-3 flex items-center justify-end gap-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={formSubmitting}
                  className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold transition-all shadow-md shadow-blue-600/20 disabled:opacity-50"
                >
                  {formSubmitting ? 'Registering...' : 'Register Machine'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* BULK CSV UPLOAD MODAL */}
      {showBulkModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in">
          <div className="w-full max-w-xl rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <FileSpreadsheet className="w-5 h-5 text-blue-500" />
                Bulk Telemetry CSV Ingestion
              </h3>
              <button
                onClick={() => setShowBulkModal(false)}
                className="p-1.5 text-slate-400 hover:text-slate-600 dark:hover:text-white transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
              Paste raw CSV telemetry records below. Required header fields typically include machine_id / source_record_id, air_temperature, process_temperature, rotational_speed, torque, tool_wear, etc.
            </p>

            {bulkStatus && (
              <div
                className={`my-3 p-3 rounded-xl border text-xs font-semibold ${
                  bulkStatus.errors && bulkStatus.errors.length > 0
                    ? 'bg-amber-500/10 border-amber-500/20 text-amber-500'
                    : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-500'
                }`}
              >
                {bulkStatus.message}
              </div>
            )}

            <form onSubmit={handleBulkSubmit} className="mt-3 space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  {plants.length > 0 ? 'Target Plant Facility' : 'New Plant Facility Name (auto-created on upload)'}
                </label>
                {plants.length > 0 ? (
                  <select
                    value={bulkPlantId}
                    onChange={(e) => setBulkPlantId(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    {plants.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    value={bulkPlantName}
                    onChange={(e) => setBulkPlantName(e.target.value)}
                    placeholder="e.g. Primary Production Facility"
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                )}
              </div>

              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  Select CSV File or Paste Raw Content
                </label>
                <input
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) {
                      const reader = new FileReader();
                      reader.onload = (event) => {
                        const content = event.target?.result as string;
                        if (content) setBulkCsvText(content);
                      };
                      reader.readAsText(file);
                    }
                  }}
                  className="w-full text-xs text-slate-500 file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 dark:file:bg-slate-800 dark:file:text-blue-400 mb-2 cursor-pointer"
                />
                <textarea
                  rows={8}
                  required
                  placeholder="machine_id,Product ID,Air temperature [K],Process temperature [K],Rotational speed [rpm],Torque [Nm],Tool wear [min]&#10;MILL-AI4I-001,L47181,298.2,308.7,1408,46.3,3"
                  value={bulkCsvText}
                  onChange={(e) => setBulkCsvText(e.target.value)}
                  className="w-full p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white font-mono text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="pt-2 flex items-center justify-end gap-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowBulkModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors font-medium"
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={bulkSubmitting || !bulkCsvText.trim()}
                  className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold transition-all shadow-md shadow-blue-600/20 disabled:opacity-50"
                >
                  {bulkSubmitting ? 'Ingesting...' : 'Ingest CSV Telemetry'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
