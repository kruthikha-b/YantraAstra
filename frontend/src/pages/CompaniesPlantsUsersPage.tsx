import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { usePlant } from '../contexts/PlantContext';
import {
  Building2,
  Factory,
  Users,
  Plus,
  RefreshCw,
  X,
  Shield,
  MapPin,
  Upload,
  UserPlus,
} from 'lucide-react';
import type { Company, Plant, User } from '../types';

export const CompaniesPlantsUsersPage: React.FC = () => {
  const { user } = useAuth();
  const { refreshPlants } = usePlant();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState<'companies' | 'plants' | 'users'>('plants');

  // Companies state
  const [companies, setCompanies] = useState<Company[]>([]);
  const [companiesLoading, setCompaniesLoading] = useState(false);
  const [showAddCompany, setShowAddCompany] = useState(false);
  const [newCompanyName, setNewCompanyName] = useState('');

  // Plants state
  const [plants, setPlants] = useState<Plant[]>([]);
  const [plantsLoading, setPlantsLoading] = useState(false);
  const [showAddPlant, setShowAddPlant] = useState(false);
  const [plantForm, setPlantForm] = useState({
    company_id: user?.company_id ? String(user.company_id) : '',
    name: '',
    location: '',
  });

  // Users state
  const [users, setUsers] = useState<User[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [showAddUser, setShowAddUser] = useState(false);
  const [userForm, setUserForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'MAINTENANCE_ENGINEER',
    company_id: user?.company_id ? String(user.company_id) : '',
  });

  useEffect(() => {
    if (user?.company_id) {
      setPlantForm((prev) => ({ ...prev, company_id: prev.company_id || String(user.company_id) }));
      setUserForm((prev) => ({ ...prev, company_id: String(user.company_id) }));
    }
  }, [user?.company_id]);

  const fetchCompanies = async () => {
    setCompaniesLoading(true);
    try {
      const res = await api.companies.list(1, 50);
      setCompanies(res.items || []);
    } catch (err) {
      console.warn('Failed to load companies:', err);
    } finally {
      setCompaniesLoading(false);
    }
  };

  const fetchPlants = async () => {
    setPlantsLoading(true);
    try {
      const res = await api.plants.list(1, 50);
      setPlants(res.items || []);
    } catch (err) {
      console.warn('Failed to load plants:', err);
    } finally {
      setPlantsLoading(false);
    }
  };

  const fetchUsers = async () => {
    setUsersLoading(true);
    try {
      const res = await api.auth.listUsers();
      setUsers(res.users || []);
    } catch (err) {
      console.warn('Failed to load users:', err);
    } finally {
      setUsersLoading(false);
    }
  };

  useEffect(() => {
    fetchCompanies();
    fetchPlants();
    fetchUsers();
  }, []);

  const handleCreateCompany = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCompanyName.trim()) return;
    try {
      await api.companies.create(newCompanyName);
      setNewCompanyName('');
      setShowAddCompany(false);
      fetchCompanies();
    } catch (err: any) {
      alert(`Error creating company: ${err?.message}`);
    }
  };

  const handleCreatePlant = async (e: React.FormEvent) => {
    e.preventDefault();
    const targetCompanyId = Number(plantForm.company_id || user?.company_id);
    if (!plantForm.name || !targetCompanyId) return;
    try {
      await api.plants.create({
        company_id: targetCompanyId,
        name: plantForm.name,
        location: plantForm.location,
      });
      setPlantForm({ company_id: user?.company_id ? String(user.company_id) : '', name: '', location: '' });
      setShowAddPlant(false);
      await fetchPlants();
      await refreshPlants();
    } catch (err: any) {
      alert(`Error creating plant: ${err?.message}`);
    }
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!userForm.email || !userForm.password || !userForm.full_name) return;
    try {
      await api.auth.register({
        company_id: Number(userForm.company_id || user?.company_id),
        email: userForm.email.trim(),
        password: userForm.password,
        full_name: userForm.full_name.trim(),
        role: userForm.role,
      });
      setUserForm({
        full_name: '',
        email: '',
        password: '',
        role: 'MAINTENANCE_ENGINEER',
        company_id: user?.company_id ? String(user.company_id) : '',
      });
      setShowAddUser(false);
      fetchUsers();
    } catch (err: any) {
      alert(`Error provisioning user: ${err?.message}`);
    }
  };

  const isAdmin = user?.role === 'ADMIN';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Organization & Plant Facilities
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Enterprise multi-facility architecture, manufacturing sites, and access control
          </p>
        </div>

        <div className="flex items-center gap-3">
          {activeTab === 'companies' && isAdmin && (
            <button
              onClick={() => setShowAddCompany(true)}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-all shadow-md shadow-blue-600/20"
            >
              <Plus className="w-4 h-4" />
              Add Company
            </button>
          )}

          {activeTab === 'plants' && (isAdmin || user?.role === 'PLANT_MANAGER') && (
            <button
              onClick={() => setShowAddPlant(true)}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-all shadow-md shadow-blue-600/20"
            >
              <Plus className="w-4 h-4" />
              Add Plant Facility
            </button>
          )}

          {activeTab === 'users' && isAdmin && (
            <button
              onClick={() => setShowAddUser(true)}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-all shadow-md shadow-blue-600/20"
            >
              <UserPlus className="w-4 h-4" />
              Provision New User
            </button>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-slate-200 dark:border-slate-800 flex items-center gap-2 text-xs font-bold">
        <button
          onClick={() => setActiveTab('plants')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-all ${
            activeTab === 'plants'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <Factory className="w-4 h-4" />
          Plants ({plants.length})
        </button>

        <button
          onClick={() => setActiveTab('companies')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-all ${
            activeTab === 'companies'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <Building2 className="w-4 h-4" />
          Companies ({companies.length})
        </button>

        <button
          onClick={() => setActiveTab('users')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-all ${
            activeTab === 'users'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <Users className="w-4 h-4" />
          User Management ({users.length})
        </button>
      </div>

      {/* PLANTS TAB */}
      {activeTab === 'plants' && (
        plantsLoading ? (
          <div className="py-16 text-center text-xs text-slate-400">Loading plant facilities...</div>
        ) : plants.length === 0 ? (
          <div className="p-10 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 text-center space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-blue-500/10 text-blue-500 flex items-center justify-center mx-auto">
              <Factory className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                No Plants Configured Yet
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md mx-auto mt-1">
                Your organization starts completely clean. Create your first plant facility or upload a telemetry CSV to automatically register equipment.
              </p>
            </div>
            <div className="flex flex-wrap items-center justify-center gap-3">
              {(isAdmin || user?.role === 'PLANT_MANAGER') && (
                <button
                  onClick={() => setShowAddPlant(true)}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-all shadow-md shadow-blue-600/20"
                >
                  <Plus className="w-4 h-4" />
                  Create First Plant
                </button>
              )}
              <button
                onClick={() => navigate('/machines?action=upload')}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold transition-colors"
              >
                <Upload className="w-4 h-4" />
                Upload Telemetry CSV
              </button>
            </div>
          </div>
        ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {plants.map((p) => (
            <div
              key={p.id}
              className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-xl bg-blue-500/10 text-blue-500 flex items-center justify-center">
                    <Factory className="w-5 h-5" />
                  </div>
                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-500">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                    Active Site
                  </span>
                </div>

                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  {p.name}
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5 mt-1">
                  <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  {p.location || 'Industrial Zone'}
                </p>

                <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-500 flex justify-between">
                  <span>Parent Company:</span>
                  <span className="font-semibold text-slate-800 dark:text-slate-200">
                    {p.company?.name || `ID #${p.company_id}`}
                  </span>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400">
                Created: {p.created_at ? new Date(p.created_at).toLocaleDateString() : '—'}
              </div>
            </div>
          ))}
        </div>
        )
      )}

      {/* COMPANIES TAB */}
      {activeTab === 'companies' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {companies.map((c) => (
            <div
              key={c.id}
              className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between"
            >
              <div>
                <div className="w-10 h-10 rounded-xl bg-blue-500/10 text-blue-500 flex items-center justify-center mb-3">
                  <Building2 className="w-5 h-5" />
                </div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  {c.name}
                </h3>
                <span className="text-[11px] text-slate-400 font-mono block mt-1">
                  Company ID: #{c.id}
                </span>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400">
                Created: {c.created_at ? new Date(c.created_at).toLocaleDateString() : '—'}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* USERS TAB */}
      {activeTab === 'users' && (
        <div className="space-y-6">
          <div className="flex items-center gap-3 p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm text-xs">
            <Shield className="w-5 h-5 text-blue-500 shrink-0" />
            <div>
              <span className="font-bold text-slate-900 dark:text-white block text-sm">
                Active Session: {user?.full_name || user?.email}
              </span>
              <span className="text-slate-500 dark:text-slate-400">
                Role: <span className="font-semibold text-blue-500">{user?.role}</span> • Company ID: #{user?.company_id}
              </span>
            </div>
          </div>

          {/* User Table */}
          <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Platform Users & Access Accounts
              </h3>
              <button
                onClick={fetchUsers}
                className="p-1.5 text-slate-400 hover:text-slate-600 dark:hover:text-white transition-colors"
                title="Refresh users"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${usersLoading ? 'animate-spin' : ''}`} />
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
                    <th className="px-5 py-3">Full Name</th>
                    <th className="px-5 py-3">Email Address</th>
                    <th className="px-5 py-3">Role</th>
                    <th className="px-5 py-3">Status</th>
                    <th className="px-5 py-3">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {users.map((u) => {
                    const roleColors: Record<string, string> = {
                      ADMIN: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
                      PLANT_MANAGER: 'bg-purple-500/10 text-purple-500 border-purple-500/20',
                      MAINTENANCE_ENGINEER: 'bg-amber-500/10 text-amber-500 border-amber-500/20',
                      VIEWER: 'bg-slate-500/10 text-slate-400 border-slate-500/20',
                    };
                    const roleStyle = roleColors[u.role] || roleColors.VIEWER;

                    return (
                      <tr key={u.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors">
                        <td className="px-5 py-3.5 font-bold text-slate-900 dark:text-white">
                          {u.full_name || 'Enterprise User'}
                        </td>
                        <td className="px-5 py-3.5 font-mono text-slate-600 dark:text-slate-300">
                          {u.email}
                        </td>
                        <td className="px-5 py-3.5">
                          <span className={`inline-flex px-2 py-0.5 rounded-full text-[10px] font-bold border ${roleStyle}`}>
                            {u.role}
                          </span>
                        </td>
                        <td className="px-5 py-3.5">
                          <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-500">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                            {u.is_active ? 'Active' : 'Inactive'}
                          </span>
                        </td>
                        <td className="px-5 py-3.5 text-slate-400 text-[11px]">
                          {u.created_at ? new Date(u.created_at).toLocaleDateString() : '—'}
                        </td>
                      </tr>
                    );
                  })}
                  {users.length === 0 && (
                    <tr>
                      <td colSpan={5} className="px-5 py-8 text-center text-slate-400">
                        {usersLoading ? 'Loading users...' : 'No users found in directory.'}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ADD USER MODAL */}
      {showAddUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <UserPlus className="w-4 h-4 text-blue-500" />
                Provision User Account
              </h3>
              <button onClick={() => setShowAddUser(false)} className="p-1 text-slate-400">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateUser} className="mt-4 space-y-3 text-xs">
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Full Name *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Marcus Vance"
                  value={userForm.full_name}
                  onChange={(e) => setUserForm({ ...userForm, full_name: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Email Address *
                </label>
                <input
                  type="email"
                  required
                  placeholder="marcus@company.com"
                  value={userForm.email}
                  onChange={(e) => setUserForm({ ...userForm, email: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Password *
                </label>
                <input
                  type="password"
                  required
                  placeholder="Minimum 6 characters"
                  value={userForm.password}
                  onChange={(e) => setUserForm({ ...userForm, password: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Assigned Role *
                </label>
                <select
                  value={userForm.role}
                  onChange={(e) => setUserForm({ ...userForm, role: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                >
                  <option value="ADMIN">ADMIN (Full Platform Authority)</option>
                  <option value="PLANT_MANAGER">PLANT_MANAGER (Operational Management)</option>
                  <option value="MAINTENANCE_ENGINEER">MAINTENANCE_ENGINEER (Technician / Dispatch)</option>
                  <option value="VIEWER">VIEWER (Read-Only Telemetry)</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Company ID *
                </label>
                <input
                  type="number"
                  required
                  value={userForm.company_id}
                  onChange={(e) => setUserForm({ ...userForm, company_id: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white font-mono"
                />
              </div>

              <div className="pt-2 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddUser(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-blue-600 text-white font-semibold"
                >
                  Provision User
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ADD COMPANY MODAL */}
      {showAddCompany && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Add Enterprise Company</h3>
              <button onClick={() => setShowAddCompany(false)} className="p-1 text-slate-400">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreateCompany} className="mt-4 space-y-3 text-xs">
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Company Legal Entity Name *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Precision Aerospace Corp"
                  value={newCompanyName}
                  onChange={(e) => setNewCompanyName(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                />
              </div>
              <div className="pt-2 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddCompany(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-blue-600 text-white font-semibold"
                >
                  Create
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ADD PLANT MODAL */}
      {showAddPlant && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Add Plant Facility</h3>
              <button onClick={() => setShowAddPlant(false)} className="p-1 text-slate-400">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreatePlant} className="mt-4 space-y-3 text-xs">
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Parent Company *
                </label>
                <select
                  required
                  value={plantForm.company_id}
                  onChange={(e) => setPlantForm({ ...plantForm, company_id: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                >
                  <option value="">Select Company</option>
                  {companies.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Plant Name *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Plant 02 - East Facility"
                  value={plantForm.name}
                  onChange={(e) => setPlantForm({ ...plantForm, name: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                />
              </div>
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Location / Physical Address
                </label>
                <input
                  type="text"
                  placeholder="e.g. Detroit, MI"
                  value={plantForm.location}
                  onChange={(e) => setPlantForm({ ...plantForm, location: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                />
              </div>
              <div className="pt-2 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddPlant(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-blue-600 text-white font-semibold"
                >
                  Create Site
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
