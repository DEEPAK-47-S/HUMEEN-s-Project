import React, { useState, useEffect, useCallback } from 'react';
import {
  Laptop,
  Cpu,
  HardDrive,
  Plus,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Search,
  Filter,
  X,
  Loader2,
  ArrowDownRight,
  ArrowUpRight,
  Boxes,
  History,
  ShieldAlert
} from 'lucide-react';
import api from '../../services/api';

interface InventoryItem {
  id: string;
  company_id: string;
  branch_id?: string | null;
  item_code: string;
  name: string;
  category: string;
  unit: string;
  current_stock: number;
  reorder_level: number;
  unit_cost: number;
  created_at: string;
  updated_at: string;
}

interface StockMovement {
  id: string;
  company_id: string;
  branch_id?: string | null;
  inventory_item_id: string;
  movement_type: 'IN' | 'OUT' | 'ADJUSTMENT';
  quantity: number;
  unit_cost: number;
  reference_type?: string | null;
  reference_id?: string | null;
  notes?: string | null;
  recorded_by?: string | null;
  created_at: string;
}

interface InventorySummary {
  total_items: number;
  total_units_in_stock: number;
  low_stock_items: number;
  inventory_valuation: number;
}

export const AssetsInventoryPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'inventory' | 'movements' | 'fixed_assets'>('inventory');
  const [fixedAssets, setFixedAssets] = useState<any[]>([]);
  const [assetForm, setAssetForm] = useState({ name: '', category: 'IT Equipment', purchase_cost: '' });
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [movements, setMovements] = useState<StockMovement[]>([]);
  const [summary, setSummary] = useState<InventorySummary | null>(null);

  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notification, setNotification] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('ALL');

  // Modals
  const [showAddItemModal, setShowAddItemModal] = useState(false);
  const [showMovementModal, setShowMovementModal] = useState(false);
  const [selectedItemForMovement, setSelectedItemForMovement] = useState<InventoryItem | null>(null);

  // Forms
  const [newItem, setNewItem] = useState({
    item_code: '',
    name: '',
    category: 'IT Equipment',
    unit: 'Unit',
    current_stock: '0',
    reorder_level: '5',
    unit_cost: '',
  });

  const [movementForm, setMovementForm] = useState({
    item_code: '',
    movement_type: 'IN',
    quantity: '1',
    notes: '',
  });

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const [sumRes, itemsRes, movRes] = await Promise.all([
        api.get<InventorySummary>('/inventory/summary'),
        api.get<InventoryItem[]>('/inventory/items'),
        api.get<StockMovement[]>('/inventory/movements'),
      ]);

      const itmList = Array.isArray(itemsRes.data) ? itemsRes.data : ((itemsRes.data as any)?.items || []);
      const movList = Array.isArray(movRes.data) ? movRes.data : ((movRes.data as any)?.movements || []);

      setSummary(sumRes.data);
      setItems(itmList);
      setMovements(movList);
    } catch (err: any) {
      console.error('Failed to load inventory assets data:', err);
      setError(err?.response?.data?.detail || 'Failed to retrieve hardware assets from backend.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleAddItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newItem.item_code.trim() || !newItem.name.trim()) return;

    try {
      setActionLoading(true);
      await api.post('/inventory/items', {
        item_code: newItem.item_code.trim(),
        name: newItem.name.trim(),
        category: newItem.category,
        unit: newItem.unit,
        current_stock: parseInt(newItem.current_stock || '0', 10),
        reorder_level: parseInt(newItem.reorder_level || '5', 10),
        unit_cost: parseFloat(newItem.unit_cost || '0.00'),
      });

      setShowAddItemModal(false);
      setNewItem({
        item_code: '',
        name: '',
        category: 'IT Equipment',
        unit: 'Unit',
        current_stock: '0',
        reorder_level: '5',
        unit_cost: '',
      });
      setNotification(`Item ${newItem.item_code} successfully registered in hardware catalog.`);
      await fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to register inventory item.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleStockMovement = async (e: React.FormEvent) => {
    e.preventDefault();
    const itemCode = selectedItemForMovement ? selectedItemForMovement.item_code : movementForm.item_code;
    if (!itemCode || !movementForm.quantity) return;

    try {
      setActionLoading(true);
      await api.post('/inventory/movement', {
        item_code: itemCode,
        movement_type: movementForm.movement_type,
        quantity: parseInt(movementForm.quantity, 10),
        notes: movementForm.notes.trim() || undefined,
      });

      setShowMovementModal(false);
      setSelectedItemForMovement(null);
      setMovementForm({
        item_code: '',
        movement_type: 'IN',
        quantity: '1',
        notes: '',
      });
      setNotification(`Stock movement logged for ${itemCode}.`);
      await fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to process stock movement.');
    } finally {
      setActionLoading(false);
    }
  };

  const openMovementModalForItem = (item: InventoryItem, movementType: 'IN' | 'OUT') => {
    setSelectedItemForMovement(item);
    setMovementForm({
      item_code: item.item_code,
      movement_type: movementType,
      quantity: '1',
      notes: movementType === 'OUT' ? 'Assigned to employee / workstation' : 'Procured buffer replenishment',
    });
    setShowMovementModal(true);
  };

  const itemList = Array.isArray(items) ? items : [];
  const filteredItems = itemList.filter((it) => {
    if (categoryFilter !== 'ALL' && it.category !== categoryFilter) return false;
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return it.item_code.toLowerCase().includes(q) || it.name.toLowerCase().includes(q);
  });

  const movList = Array.isArray(movements) ? movements : [];
  const filteredMovements = movList.filter((m) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      (m.notes && m.notes.toLowerCase().includes(q)) ||
      m.movement_type.toLowerCase().includes(q) ||
      m.id.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <Laptop className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Assets & Hardware Inventory</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Track enterprise hardware lifecycle, employee laptop assignments, and branch buffer stock.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={() => fetchData()}
            disabled={loading}
            className="inline-flex items-center space-x-1.5 px-3 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 bg-white hover:bg-gray-50 transition-colors shadow-xs"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            onClick={() => setShowAddItemModal(true)}
            className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
          >
            <Plus className="w-4 h-4" />
            <span>Register New Item</span>
          </button>
        </div>
      </div>

      {notification && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold rounded-lg flex items-center justify-between">
          <span>{notification}</span>
          <button onClick={() => setNotification(null)} className="text-emerald-600 hover:text-emerald-900 font-bold">×</button>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Catalog Items</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {summary ? `${summary.total_items} Models` : '—'}
          </div>
          <div className="text-xs text-primary font-medium mt-1">Hardware SKUs Tracked</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Units in Stock</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">
            {summary ? `${summary.total_units_in_stock} Units` : '—'}
          </div>
          <div className="text-xs text-text-muted mt-1">Across all enterprise branches</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Stock Alerts</div>
          <div className="text-2xl font-bold text-amber-600 mt-2">
            {summary ? `${summary.low_stock_items} Low Stock` : '—'}
          </div>
          <div className="text-xs text-amber-700 font-medium mt-1">Below minimum threshold</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Inventory Valuation</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {summary ? `₹${Number(summary.inventory_valuation).toLocaleString('en-IN')}` : '₹0'}
          </div>
          <div className="text-xs text-emerald-600 font-medium mt-1">Current asset book value</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-border">
        <button
          onClick={() => setActiveTab('inventory')}
          className={`py-3 px-5 text-sm font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'inventory'
              ? 'border-primary text-primary'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <Boxes className="w-4 h-4" />
          <span>Hardware Catalog ({items.length})</span>
        </button>
        <button
          onClick={() => setActiveTab('movements')}
          className={`py-3 px-5 text-sm font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'movements'
              ? 'border-primary text-primary'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <History className="w-4 h-4" />
          <span>Movement History ({movements.length})</span>
        </button>
        <button
          onClick={async () => {
            setActiveTab('fixed_assets');
            const res = await api.get<any[]>('/finance/assets').catch(() => ({ data: [] }));
            setFixedAssets(res.data || []);
          }}
          className={`py-3 px-5 text-sm font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'fixed_assets'
              ? 'border-primary text-primary'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <Laptop className="w-4 h-4" />
          <span>Fixed Assets ({fixedAssets.length})</span>
        </button>
      </div>

      {/* Search Toolbar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-white p-3 rounded-xl border border-border shadow-xs">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search code or description..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary focus:border-primary"
          />
        </div>
        {activeTab === 'inventory' && (
          <div className="flex items-center space-x-2 w-full sm:w-auto">
            <Filter className="w-4 h-4 text-gray-400" />
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="text-xs py-1.5 px-2.5 rounded-lg border border-gray-300 bg-white text-gray-700"
            >
              <option value="ALL">All Categories</option>
              <option value="IT Equipment">IT Equipment</option>
              <option value="Laptops">Laptops</option>
              <option value="Monitors">Monitors</option>
              <option value="Networking">Networking</option>
              <option value="Office Equipment">Office Equipment</option>
            </select>
          </div>
        )}
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-800 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => fetchData()} className="text-red-700 underline font-semibold ml-2">Retry</button>
        </div>
      )}

      {/* Main Content */}
      {loading ? (
        <div className="bg-white border border-border rounded-xl p-12 text-center text-gray-500">
          <Loader2 className="w-8 h-8 animate-spin mx-auto text-primary mb-2" />
          <p className="text-sm">Querying asset repository from HUMEEN OS backend...</p>
        </div>
      ) : activeTab === 'fixed_assets' ? (
        <div className="bg-white border border-border rounded-xl shadow-xs p-4 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-gray-800">Fixed Asset Register & Lifecycle</h3>
            <button
              onClick={async () => {
                await api.post('/finance/assets/depreciation', {});
                const res = await api.get<any[]>('/finance/assets').catch(() => ({ data: [] }));
                setFixedAssets(res.data || []);
                setNotification('Depreciation run completed.');
              }}
              className="px-3 py-1.5 bg-primary text-white text-xs font-semibold rounded-lg"
            >
              Run Depreciation
            </button>
          </div>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!assetForm.name.trim() || !assetForm.purchase_cost) return;
              await api.post('/finance/assets', {
                name: assetForm.name.trim(),
                category: assetForm.category,
                purchase_cost: Number(assetForm.purchase_cost),
              });
              setAssetForm({ name: '', category: 'IT Equipment', purchase_cost: '' });
              const res = await api.get<any[]>('/finance/assets').catch(() => ({ data: [] }));
              setFixedAssets(res.data || []);
              setNotification('Fixed asset registered.');
            }}
            className="grid grid-cols-1 sm:grid-cols-4 gap-2"
          >
            <input placeholder="Asset name" value={assetForm.name} onChange={(e) => setAssetForm({ ...assetForm, name: e.target.value })} className="px-2.5 py-1.5 text-xs border border-border rounded-lg" required />
            <input placeholder="Category" value={assetForm.category} onChange={(e) => setAssetForm({ ...assetForm, category: e.target.value })} className="px-2.5 py-1.5 text-xs border border-border rounded-lg" />
            <input type="number" placeholder="Purchase cost (₹)" value={assetForm.purchase_cost} onChange={(e) => setAssetForm({ ...assetForm, purchase_cost: e.target.value })} className="px-2.5 py-1.5 text-xs border border-border rounded-lg" required />
            <button type="submit" className="px-3 py-1.5 bg-navy text-white text-xs font-semibold rounded-lg">Register Asset</button>
          </form>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-gray-50 text-gray-600 uppercase">
                <tr>
                  <th className="p-2.5">Asset</th>
                  <th className="p-2.5">Category</th>
                  <th className="p-2.5">Status</th>
                  <th className="p-2.5">Value</th>
                  <th className="p-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {fixedAssets.length === 0 ? (
                  <tr><td colSpan={5} className="p-6 text-center text-gray-400">No fixed assets registered.</td></tr>
                ) : (
                  fixedAssets.map((a) => (
                    <tr key={a.id}>
                      <td className="p-2.5 font-semibold text-gray-800">{a.name || a.asset_name}</td>
                      <td className="p-2.5 text-gray-600">{a.category || 'General'}</td>
                      <td className="p-2.5">{a.status || 'Active'}</td>
                      <td className="p-2.5">₹{Number(a.current_value ?? a.purchase_cost ?? 0).toLocaleString()}</td>
                      <td className="p-2.5 text-right space-x-2">
                        <button
                          onClick={async () => {
                            const empId = window.prompt('Employee ID to assign:');
                            if (!empId) return;
                            await api.post(`/finance/assets/${a.id}/assign`, { employee_id: empId });
                            const res = await api.get<any[]>('/finance/assets').catch(() => ({ data: [] }));
                            setFixedAssets(res.data || []);
                            setNotification('Asset assigned.');
                          }}
                          className="text-blue-600 hover:underline"
                        >
                          Assign
                        </button>
                        <button
                          onClick={async () => {
                            const branchId = window.prompt('Target Branch ID:');
                            if (!branchId) return;
                            await api.post(`/finance/assets/${a.id}/transfer`, { to_branch_id: branchId });
                            const res = await api.get<any[]>('/finance/assets').catch(() => ({ data: [] }));
                            setFixedAssets(res.data || []);
                            setNotification('Asset transferred.');
                          }}
                          className="text-indigo-600 hover:underline"
                        >
                          Transfer
                        </button>
                        <button
                          onClick={async () => {
                            const cost = window.prompt('Maintenance cost (₹):', '0');
                            if (cost === null) return;
                            await api.post(`/finance/assets/${a.id}/maintenance`, { cost: Number(cost || 0), description: 'Scheduled maintenance' });
                            setNotification('Maintenance recorded.');
                          }}
                          className="text-amber-600 hover:underline"
                        >
                          Maint.
                        </button>
                        <button
                          onClick={async () => {
                            await api.post(`/finance/assets/${a.id}/return`, { condition: 'Good', remarks: 'Returned via UI' });
                            const res = await api.get<any[]>('/finance/assets').catch(() => ({ data: [] }));
                            setFixedAssets(res.data || []);
                            setNotification('Asset returned.');
                          }}
                          className="text-primary hover:underline"
                        >
                          Return
                        </button>
                        <button
                          onClick={async () => {
                            await api.post('/finance/assets/dispose', { asset_id: a.id, disposal_value: 0, reason: 'Disposed via UI' });
                            const res = await api.get<any[]>('/finance/assets').catch(() => ({ data: [] }));
                            setFixedAssets(res.data || []);
                            setNotification('Asset disposed.');
                          }}
                          className="text-red-600 hover:underline"
                        >
                          Dispose
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : activeTab === 'inventory' ? (
        <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
          {filteredItems.length === 0 ? (
            <div className="py-16 text-center text-gray-500">
              <Laptop className="w-10 h-10 mx-auto text-gray-300 mb-2" />
              <p className="text-base font-medium text-gray-700">No hardware items found</p>
              <p className="text-xs text-gray-400 mt-1">Register a hardware model to begin stock tracking.</p>
            </div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
                <tr>
                  <th className="px-6 py-3">Code</th>
                  <th className="px-6 py-3">Hardware & Description</th>
                  <th className="px-6 py-3">Category</th>
                  <th className="px-6 py-3">Stock Units</th>
                  <th className="px-6 py-3">Unit Cost</th>
                  <th className="px-6 py-3">Total Value</th>
                  <th className="px-6 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredItems.map((it) => {
                  const isLow = it.current_stock <= it.reorder_level;
                  const totalVal = it.current_stock * Number(it.unit_cost);
                  return (
                    <tr key={it.id} className="hover:bg-gray-50 transition-colors">
                      <td className="px-6 py-4 font-mono font-medium text-primary">{it.item_code}</td>
                      <td className="px-6 py-4">
                        <div className="font-medium text-gray-900">{it.name}</div>
                        <div className="text-xs text-gray-400">Unit: {it.unit}</div>
                      </td>
                      <td className="px-6 py-4 text-xs font-medium text-gray-600">{it.category}</td>
                      <td className="px-6 py-4">
                        <div className="flex items-center space-x-2">
                          <span className="font-bold text-gray-900">{it.current_stock}</span>
                          {isLow ? (
                            <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">
                              <AlertCircle className="w-3 h-3" />
                              <span>Reorder (Min {it.reorder_level})</span>
                            </span>
                          ) : (
                            <span className="text-xs text-emerald-600 font-medium">Optimal</span>
                          )}
                        </div>
                      </td>
                      <td className="px-6 py-4 font-mono text-gray-700">
                        ₹{Number(it.unit_cost).toLocaleString('en-IN')}
                      </td>
                      <td className="px-6 py-4 font-mono font-semibold text-gray-900">
                        ₹{totalVal.toLocaleString('en-IN')}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <div className="flex items-center justify-end space-x-1.5">
                          <button
                            onClick={() => openMovementModalForItem(it, 'IN')}
                            title="Stock IN (Add items)"
                            className="inline-flex items-center space-x-1 px-2 py-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 rounded text-xs font-medium border border-emerald-200"
                          >
                            <ArrowDownRight className="w-3.5 h-3.5" />
                            <span>IN</span>
                          </button>
                          <button
                            onClick={() => openMovementModalForItem(it, 'OUT')}
                            disabled={it.current_stock <= 0}
                            title="Stock OUT (Assign / Deploy)"
                            className="inline-flex items-center space-x-1 px-2 py-1 bg-blue-50 hover:bg-blue-100 disabled:opacity-50 text-blue-700 rounded text-xs font-medium border border-blue-200"
                          >
                            <ArrowUpRight className="w-3.5 h-3.5" />
                            <span>OUT</span>
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      ) : (
        /* Movements Table */
        <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
          {filteredMovements.length === 0 ? (
            <div className="py-16 text-center text-gray-500">
              <History className="w-10 h-10 mx-auto text-gray-300 mb-2" />
              <p className="text-base font-medium text-gray-700">No stock movements recorded yet</p>
              <p className="text-xs text-gray-400 mt-1">Inbound receipts and employee assignments will log here.</p>
            </div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
                <tr>
                  <th className="px-6 py-3">Movement Type</th>
                  <th className="px-6 py-3">Quantity</th>
                  <th className="px-6 py-3">Notes & Reason</th>
                  <th className="px-6 py-3">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredMovements.map((mov) => (
                  <tr key={mov.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4">
                      <span
                        className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                          mov.movement_type === 'IN'
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : mov.movement_type === 'OUT'
                            ? 'bg-blue-50 text-blue-700 border border-blue-200'
                            : 'bg-amber-50 text-amber-700 border border-amber-200'
                        }`}
                      >
                        {mov.movement_type === 'IN' ? (
                          <ArrowDownRight className="w-3.5 h-3.5" />
                        ) : (
                          <ArrowUpRight className="w-3.5 h-3.5" />
                        )}
                        <span>{mov.movement_type}</span>
                      </span>
                    </td>
                    <td className="px-6 py-4 font-mono font-bold text-gray-900">
                      {mov.movement_type === 'OUT' ? `-${mov.quantity}` : `+${mov.quantity}`}
                    </td>
                    <td className="px-6 py-4 text-xs text-gray-700">{mov.notes || 'Routine stock operation'}</td>
                    <td className="px-6 py-4 text-xs text-gray-500 font-mono">
                      {new Date(mov.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Register New Item Modal */}
      {showAddItemModal && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl animate-in fade-in">
            <div className="flex items-center justify-between pb-4 border-b border-border">
              <h3 className="text-lg font-bold text-gray-900">Register Hardware Item</h3>
              <button onClick={() => setShowAddItemModal(false)} className="text-gray-400 hover:text-gray-600 p-1">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleAddItem} className="space-y-4 pt-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Item Code / SKU *
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. LAP-M3-01"
                    value={newItem.item_code}
                    onChange={(e) => setNewItem({ ...newItem, item_code: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Category
                  </label>
                  <select
                    value={newItem.category}
                    onChange={(e) => setNewItem({ ...newItem, category: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 bg-white"
                  >
                    <option value="IT Equipment">IT Equipment</option>
                    <option value="Laptops">Laptops</option>
                    <option value="Monitors">Monitors</option>
                    <option value="Networking">Networking</option>
                    <option value="Office Equipment">Office Equipment</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Item Name & Model *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. MacBook Pro 16&quot; M3 Max 64GB"
                  value={newItem.name}
                  onChange={(e) => setNewItem({ ...newItem, name: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                />
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Initial Stock
                  </label>
                  <input
                    type="number"
                    min="0"
                    value={newItem.current_stock}
                    onChange={(e) => setNewItem({ ...newItem, current_stock: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Reorder Alert
                  </label>
                  <input
                    type="number"
                    min="0"
                    value={newItem.reorder_level}
                    onChange={(e) => setNewItem({ ...newItem, reorder_level: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Unit Cost (₹)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    placeholder="250000"
                    value={newItem.unit_cost}
                    onChange={(e) => setNewItem({ ...newItem, unit_cost: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end space-x-3 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => setShowAddItemModal(false)}
                  className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="inline-flex items-center space-x-1.5 px-4 py-2 bg-primary hover:bg-primary-hover disabled:opacity-50 text-white rounded-lg text-sm font-medium"
                >
                  {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                  <span>Register Item</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Stock Movement Modal */}
      {showMovementModal && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl animate-in fade-in">
            <div className="flex items-center justify-between pb-4 border-b border-border">
              <h3 className="text-lg font-bold text-gray-900">
                Log Stock Movement: {selectedItemForMovement?.item_code || movementForm.item_code}
              </h3>
              <button
                onClick={() => {
                  setShowMovementModal(false);
                  setSelectedItemForMovement(null);
                }}
                className="text-gray-400 hover:text-gray-600 p-1"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleStockMovement} className="space-y-4 pt-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Movement Type
                </label>
                <select
                  value={movementForm.movement_type}
                  onChange={(e) => setMovementForm({ ...movementForm, movement_type: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 bg-white"
                >
                  <option value="IN">Stock IN (Receive new batch)</option>
                  <option value="OUT">Stock OUT (Assign / Deploy to employee)</option>
                  <option value="ADJUSTMENT">Stock Adjustment (Audit count)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Quantity (Units) *
                </label>
                <input
                  type="number"
                  min="1"
                  required
                  value={movementForm.quantity}
                  onChange={(e) => setMovementForm({ ...movementForm, quantity: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Reason / Assignment Notes
                </label>
                <textarea
                  rows={2}
                  placeholder="e.g. Deployed to S. Ramanathan for AI Engineering"
                  value={movementForm.notes}
                  onChange={(e) => setMovementForm({ ...movementForm, notes: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                />
              </div>

              <div className="flex items-center justify-end space-x-3 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => {
                    setShowMovementModal(false);
                    setSelectedItemForMovement(null);
                  }}
                  className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="inline-flex items-center space-x-1.5 px-4 py-2 bg-primary hover:bg-primary-hover disabled:opacity-50 text-white rounded-lg text-sm font-medium"
                >
                  {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
                  <span>Record Movement</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
