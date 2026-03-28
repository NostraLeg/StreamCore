import React, { useState, useEffect, useCallback } from 'react';
import {
  Puzzle,
  Power,
  PowerOff,
  Settings,
  Trash2,
  Activity,
  ChevronDown,
  ChevronUp,
  RefreshCw,
  AlertCircle,
  CheckCircle,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import axios from 'axios';

const API_BASE = `${process.env.REACT_APP_BACKEND_URL}/api`;

// ── Status badge ──────────────────────────────────────────────────────────────
const StatusBadge = ({ status }) => {
  const styles = {
    enabled: 'bg-green-700 text-green-100',
    disabled: 'bg-gray-600 text-gray-300',
    error: 'bg-red-700 text-red-100',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-medium ${styles[status] || styles.disabled}`}>
      {status?.toUpperCase()}
    </span>
  );
};

// ── Config editor modal ───────────────────────────────────────────────────────
const ConfigModal = ({ plugin, onClose, onSave }) => {
  const [draft, setDraft] = useState(JSON.stringify(plugin.config || {}, null, 2));
  const [error, setError] = useState('');

  const handleSave = () => {
    try {
      const parsed = JSON.parse(draft);
      onSave(plugin.id, parsed);
      onClose();
    } catch {
      setError('Invalid JSON – please fix the syntax before saving.');
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-60 flex items-center justify-center z-50">
      <div className="bg-gray-800 rounded-lg w-full max-w-lg p-6 border border-gray-700 shadow-xl">
        <h3 className="text-lg font-bold text-white mb-1">{plugin.name}</h3>
        <p className="text-gray-400 text-sm mb-4">Edit configuration (JSON)</p>

        <textarea
          className="w-full h-48 bg-gray-900 text-green-300 font-mono text-sm p-3 rounded border border-gray-600 focus:outline-none focus:border-blue-500 resize-none"
          value={draft}
          onChange={e => { setDraft(e.target.value); setError(''); }}
        />

        {error && (
          <p className="text-red-400 text-xs mt-1 flex items-center gap-1">
            <AlertCircle size={12} /> {error}
          </p>
        )}

        <div className="flex justify-end gap-3 mt-4">
          <button onClick={onClose} className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded text-sm transition-colors">
            Cancel
          </button>
          <button onClick={handleSave} className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded text-sm transition-colors">
            Save
          </button>
        </div>
      </div>
    </div>
  );
};

// ── Single plugin card ────────────────────────────────────────────────────────
const PluginCard = ({ plugin, onToggle, onConfig, onUninstall }) => {
  const [expanded, setExpanded] = useState(false);
  const isEnabled = plugin.status === 'enabled';

  return (
    <div className="bg-gray-800 border border-gray-700 rounded-lg overflow-hidden">
      <div className="p-4 flex items-start justify-between gap-4">
        {/* Info */}
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <div className="mt-0.5 text-blue-400 flex-shrink-0">
            <Puzzle size={20} />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-semibold text-white">{plugin.name}</span>
              <span className="text-gray-500 text-xs">v{plugin.version}</span>
              <StatusBadge status={plugin.status} />
              {plugin.is_builtin && (
                <span className="bg-indigo-800 text-indigo-200 px-1.5 py-0.5 rounded text-xs">built-in</span>
              )}
            </div>
            <p className="text-gray-400 text-sm mt-1 truncate">{plugin.description}</p>
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 flex-shrink-0">
          <button
            title={isEnabled ? 'Disable' : 'Enable'}
            onClick={() => onToggle(plugin)}
            className={`p-1.5 rounded transition-colors ${isEnabled ? 'text-green-400 hover:text-red-400' : 'text-gray-500 hover:text-green-400'}`}
          >
            {isEnabled ? <Power size={16} /> : <PowerOff size={16} />}
          </button>
          <button
            title="Configure"
            onClick={() => onConfig(plugin)}
            className="p-1.5 text-gray-400 hover:text-blue-400 rounded transition-colors"
          >
            <Settings size={16} />
          </button>
          {!plugin.is_builtin && (
            <button
              title="Uninstall"
              onClick={() => onUninstall(plugin)}
              className="p-1.5 text-gray-500 hover:text-red-400 rounded transition-colors"
            >
              <Trash2 size={16} />
            </button>
          )}
          <button
            onClick={() => setExpanded(v => !v)}
            className="p-1.5 text-gray-500 hover:text-white rounded transition-colors"
          >
            {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
        </div>
      </div>

      {/* Expanded detail */}
      {expanded && (
        <div className="border-t border-gray-700 px-4 py-3 bg-gray-850">
          <p className="text-gray-400 text-xs font-semibold mb-2 uppercase tracking-wide">Subscribed hooks</p>
          <div className="flex flex-wrap gap-1.5 mb-3">
            {(plugin.hooks || []).length === 0
              ? <span className="text-gray-500 text-xs">none</span>
              : plugin.hooks.map(h => (
                  <span key={h} className="bg-gray-700 text-gray-200 text-xs px-2 py-0.5 rounded font-mono">
                    {h}
                  </span>
                ))
            }
          </div>

          {Object.keys(plugin.config || {}).length > 0 && (
            <>
              <p className="text-gray-400 text-xs font-semibold mb-2 uppercase tracking-wide">Current config</p>
              <pre className="bg-gray-900 text-green-300 text-xs p-2 rounded overflow-auto max-h-32 font-mono">
                {JSON.stringify(plugin.config, null, 2)}
              </pre>
            </>
          )}
        </div>
      )}
    </div>
  );
};

// ── Hook reference table ──────────────────────────────────────────────────────
const HOOK_DOCS = [
  { hook: 'on_login', description: 'Fired after a successful user authentication' },
  { hook: 'on_channel_create', description: 'Fired when a new IPTV channel is created' },
  { hook: 'on_channel_view', description: 'Fired when a channel stream is accessed' },
  { hook: 'on_channel_list', description: 'Fired when the channel list is fetched' },
  { hook: 'on_playlist_create', description: 'Fired when a new playlist is created' },
  { hook: 'on_access_code_create', description: 'Fired when an access code is generated' },
  { hook: 'on_access_code_use', description: 'Fired when an access code is redeemed' },
];

// ── Main component ────────────────────────────────────────────────────────────
const PluginManager = () => {
  const { token } = useAuth();
  const [plugins, setPlugins] = useState([]);
  const [analyticsEvents, setAnalyticsEvents] = useState([]);
  const [filter, setFilter] = useState('all');
  const [activeTab, setActiveTab] = useState('plugins');
  const [configTarget, setConfigTarget] = useState(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState(null); // { type: 'success'|'error', text }

  const authHeaders = { Authorization: `Bearer ${token}` };

  const flash = (type, text) => {
    setMessage({ type, text });
    setTimeout(() => setMessage(null), 3500);
  };

  const loadPlugins = useCallback(async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_BASE}/plugins`, { headers: authHeaders });
      setPlugins(res.data);
    } catch (e) {
      flash('error', 'Failed to load plugins');
    }
    setLoading(false);
  }, [token]);

  const loadAnalytics = useCallback(async () => {
    try {
      const res = await axios.get(`${API_BASE}/plugins/analytics/events?limit=50`, { headers: authHeaders });
      setAnalyticsEvents(res.data);
    } catch {
      // analytics may be empty; silent fail
    }
  }, [token]);

  useEffect(() => {
    loadPlugins();
    loadAnalytics();
  }, [loadPlugins, loadAnalytics]);

  const handleToggle = async (plugin) => {
    const action = plugin.status === 'enabled' ? 'disable' : 'enable';
    try {
      const res = await axios.put(`${API_BASE}/plugins/${plugin.id}/${action}`, {}, { headers: authHeaders });
      setPlugins(prev => prev.map(p => p.id === plugin.id ? res.data : p));
      flash('success', `${plugin.name} ${action}d`);
    } catch {
      flash('error', `Failed to ${action} ${plugin.name}`);
    }
  };

  const handleSaveConfig = async (pluginId, config) => {
    try {
      const res = await axios.put(`${API_BASE}/plugins/${pluginId}/config`, { config }, { headers: authHeaders });
      setPlugins(prev => prev.map(p => p.id === pluginId ? res.data : p));
      flash('success', 'Configuration saved');
    } catch {
      flash('error', 'Failed to save configuration');
    }
  };

  const handleUninstall = async (plugin) => {
    if (!window.confirm(`Uninstall "${plugin.name}"? This cannot be undone.`)) return;
    try {
      await axios.delete(`${API_BASE}/plugins/${plugin.id}`, { headers: authHeaders });
      setPlugins(prev => prev.filter(p => p.id !== plugin.id));
      flash('success', `${plugin.name} uninstalled`);
    } catch (e) {
      flash('error', e.response?.data?.detail || 'Failed to uninstall plugin');
    }
  };

  const filtered = plugins.filter(p =>
    filter === 'all' ? true :
    filter === 'enabled' ? p.status === 'enabled' :
    p.status !== 'enabled'
  );

  const enabledCount = plugins.filter(p => p.status === 'enabled').length;

  return (
    <div className="p-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Puzzle className="text-blue-400" size={24} />
            Plugin Manager
          </h1>
          <p className="text-gray-400 text-sm mt-1">
            {enabledCount}/{plugins.length} plugins active
          </p>
        </div>
        <button
          onClick={() => { loadPlugins(); loadAnalytics(); }}
          className="flex items-center gap-1.5 text-sm text-gray-400 hover:text-white transition-colors"
        >
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* Flash message */}
      {message && (
        <div className={`flex items-center gap-2 mb-4 px-4 py-3 rounded text-sm ${
          message.type === 'success' ? 'bg-green-800 text-green-100' : 'bg-red-800 text-red-100'
        }`}>
          {message.type === 'success' ? <CheckCircle size={14} /> : <AlertCircle size={14} />}
          {message.text}
        </div>
      )}

      {/* Tab bar */}
      <div className="flex gap-1 mb-6 border-b border-gray-700">
        {['plugins', 'analytics', 'hooks'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 text-sm font-medium capitalize transition-colors -mb-px border-b-2 ${
              activeTab === tab
                ? 'border-blue-500 text-blue-400'
                : 'border-transparent text-gray-400 hover:text-white'
            }`}
          >
            {tab === 'analytics' ? 'Analytics Events' : tab === 'hooks' ? 'Hook Reference' : 'Plugins'}
          </button>
        ))}
      </div>

      {/* ── Plugins tab ── */}
      {activeTab === 'plugins' && (
        <>
          {/* Filter tabs */}
          <div className="flex gap-2 mb-4">
            {['all', 'enabled', 'disabled'].map(f => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-3 py-1.5 rounded text-xs font-medium transition-colors capitalize ${
                  filter === f ? 'bg-blue-700 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                }`}
              >
                {f}
              </button>
            ))}
          </div>

          {loading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin w-6 h-6 border-4 border-blue-500 border-t-transparent rounded-full" />
            </div>
          ) : filtered.length === 0 ? (
            <p className="text-gray-500 text-center py-12">No plugins found.</p>
          ) : (
            <div className="space-y-3">
              {filtered.map(plugin => (
                <PluginCard
                  key={plugin.id}
                  plugin={plugin}
                  onToggle={handleToggle}
                  onConfig={setConfigTarget}
                  onUninstall={handleUninstall}
                />
              ))}
            </div>
          )}
        </>
      )}

      {/* ── Analytics tab ── */}
      {activeTab === 'analytics' && (
        <div>
          {analyticsEvents.length === 0 ? (
            <p className="text-gray-500 text-center py-12">No analytics events yet. Events are recorded as users interact with the platform.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-gray-300">
                <thead>
                  <tr className="text-gray-500 text-xs uppercase border-b border-gray-700">
                    <th className="pb-2 text-left">Hook</th>
                    <th className="pb-2 text-left">Payload</th>
                    <th className="pb-2 text-left whitespace-nowrap">Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {analyticsEvents.map(ev => (
                    <tr key={ev.id} className="border-b border-gray-800 hover:bg-gray-800">
                      <td className="py-2 pr-4">
                        <span className="bg-gray-700 text-blue-300 font-mono text-xs px-1.5 py-0.5 rounded">
                          {ev.hook}
                        </span>
                      </td>
                      <td className="py-2 pr-4 font-mono text-xs text-gray-400 max-w-xs truncate">
                        {JSON.stringify(ev.payload)}
                      </td>
                      <td className="py-2 text-gray-500 text-xs whitespace-nowrap">
                        {new Date(ev.timestamp).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ── Hook reference tab ── */}
      {activeTab === 'hooks' && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-gray-300">
            <thead>
              <tr className="text-gray-500 text-xs uppercase border-b border-gray-700">
                <th className="pb-2 text-left pr-6">Hook name</th>
                <th className="pb-2 text-left">Description</th>
              </tr>
            </thead>
            <tbody>
              {HOOK_DOCS.map(({ hook, description }) => (
                <tr key={hook} className="border-b border-gray-800 hover:bg-gray-800">
                  <td className="py-2.5 pr-6">
                    <span className="font-mono text-xs bg-gray-700 text-green-300 px-2 py-0.5 rounded">
                      {hook}
                    </span>
                  </td>
                  <td className="py-2.5 text-gray-400">{description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Config modal */}
      {configTarget && (
        <ConfigModal
          plugin={configTarget}
          onClose={() => setConfigTarget(null)}
          onSave={handleSaveConfig}
        />
      )}
    </div>
  );
};

export default PluginManager;
