import React, { useState, useEffect, useCallback } from 'react';
import {
  Puzzle,
  Power,
  PowerOff,
  Trash2,
  Settings,
  ChevronDown,
  ChevronUp,
  AlertCircle,
  CheckCircle,
  Clock,
  RefreshCw,
  BarChart3,
} from 'lucide-react';
import axios from 'axios';

const API_BASE = `${process.env.REACT_APP_BACKEND_URL}/api`;

// ─── Status badge ────────────────────────────────────────────────────────────

const StatusBadge = ({ status }) => {
  const map = {
    active:   { color: 'bg-green-100 text-green-800',  icon: CheckCircle, label: 'Active' },
    inactive: { color: 'bg-gray-100 text-gray-600',    icon: Clock,        label: 'Inactive' },
    error:    { color: 'bg-red-100 text-red-800',      icon: AlertCircle,  label: 'Error' },
  };
  const { color, icon: Icon, label } = map[status] || map.inactive;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${color}`}>
      <Icon size={11} />
      {label}
    </span>
  );
};

// ─── Config editor ───────────────────────────────────────────────────────────

const ConfigEditor = ({ plugin, onSave, onClose }) => {
  const [config, setConfig] = useState({ ...plugin.config });
  const [saving, setSaving] = useState(false);

  const handleChange = (key, value) => {
    setConfig(prev => ({ ...prev, [key]: value }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await onSave(plugin.id, config);
      onClose();
    } finally {
      setSaving(false);
    }
  };

  const renderField = (key, schema) => {
    const value = config[key] ?? schema.default ?? '';
    switch (schema.type) {
      case 'boolean':
        return (
          <label key={key} className="flex items-center gap-3 cursor-pointer">
            <div
              onClick={() => handleChange(key, !value)}
              className={`relative w-10 h-5 rounded-full transition-colors ${value ? 'bg-blue-500' : 'bg-gray-300'}`}
            >
              <div className={`absolute top-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform ${value ? 'translate-x-5' : 'translate-x-0.5'}`} />
            </div>
            <span className="text-sm text-gray-700">{schema.label}</span>
          </label>
        );
      case 'integer':
        return (
          <div key={key}>
            <label className="block text-xs font-medium text-gray-600 mb-1">{schema.label}</label>
            <input
              type="number"
              value={value}
              min={schema.min}
              max={schema.max}
              onChange={e => handleChange(key, parseInt(e.target.value, 10) || 0)}
              className="w-full px-3 py-1.5 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
            />
          </div>
        );
      default:
        return (
          <div key={key}>
            <label className="block text-xs font-medium text-gray-600 mb-1">{schema.label}</label>
            <input
              type="text"
              value={value}
              placeholder={schema.placeholder || ''}
              onChange={e => handleChange(key, e.target.value)}
              className="w-full px-3 py-1.5 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
            />
          </div>
        );
    }
  };

  const hasSchema = plugin.config_schema && Object.keys(plugin.config_schema).length > 0;

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 overflow-hidden">
        <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-4">
          <h3 className="text-white font-semibold text-lg">{plugin.name} — Configuration</h3>
          <p className="text-blue-100 text-sm mt-0.5">v{plugin.version} by {plugin.author}</p>
        </div>
        <div className="p-6 space-y-4">
          {hasSchema
            ? Object.entries(plugin.config_schema).map(([key, schema]) => renderField(key, schema))
            : <p className="text-sm text-gray-500">No configurable settings for this plugin.</p>
          }
        </div>
        <div className="flex gap-3 px-6 pb-6">
          <button
            onClick={handleSave}
            disabled={saving}
            className="flex-1 bg-blue-600 hover:bg-blue-700 text-white py-2 rounded-xl text-sm font-medium transition-colors disabled:opacity-50"
          >
            {saving ? 'Saving…' : 'Save Configuration'}
          </button>
          <button
            onClick={onClose}
            className="px-4 py-2 border border-gray-200 rounded-xl text-sm text-gray-600 hover:bg-gray-50 transition-colors"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
};

// ─── Plugin card ─────────────────────────────────────────────────────────────

const PluginCard = ({ plugin, onEnable, onDisable, onConfigSave, onUninstall }) => {
  const [expanded, setExpanded] = useState(false);
  const [configOpen, setConfigOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const toggle = async () => {
    setBusy(true);
    try {
      if (plugin.status === 'active') await onDisable(plugin.id);
      else await onEnable(plugin.id);
    } finally {
      setBusy(false);
    }
  };

  const HOOK_LABELS = {
    on_channel_create:       'Channel Created',
    on_channel_delete:       'Channel Deleted',
    on_playlist_create:      'Playlist Created',
    on_stream_access:        'Stream Accessed',
    on_user_login:           'User Login',
    on_access_code_generate: 'Access Code Generated',
  };

  return (
    <>
      {configOpen && (
        <ConfigEditor
          plugin={plugin}
          onSave={onConfigSave}
          onClose={() => setConfigOpen(false)}
        />
      )}
      <div className={`bg-white rounded-2xl border transition-shadow ${plugin.status === 'active' ? 'border-blue-200 shadow-blue-50 shadow-md' : 'border-gray-200 shadow-sm'}`}>
        {/* Header */}
        <div className="flex items-start gap-4 p-5">
          <div className={`w-11 h-11 rounded-xl flex items-center justify-center flex-shrink-0 ${plugin.status === 'active' ? 'bg-blue-100' : 'bg-gray-100'}`}>
            <Puzzle size={22} className={plugin.status === 'active' ? 'text-blue-600' : 'text-gray-400'} />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="font-semibold text-gray-900 text-sm">{plugin.name}</h3>
              <StatusBadge status={plugin.status} />
            </div>
            <p className="text-xs text-gray-500 mt-0.5">v{plugin.version} · {plugin.author}</p>
            <p className="text-sm text-gray-600 mt-1 line-clamp-2">{plugin.description}</p>
          </div>
          <button
            onClick={() => setExpanded(e => !e)}
            className="text-gray-400 hover:text-gray-600 transition-colors"
            aria-label="Toggle details"
          >
            {expanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
          </button>
        </div>

        {/* Error banner */}
        {plugin.status === 'error' && plugin.error_message && (
          <div className="mx-5 mb-4 flex items-start gap-2 bg-red-50 border border-red-200 rounded-xl p-3">
            <AlertCircle size={15} className="text-red-500 flex-shrink-0 mt-0.5" />
            <p className="text-xs text-red-700">{plugin.error_message}</p>
          </div>
        )}

        {/* Expanded details */}
        {expanded && (
          <div className="px-5 pb-4 space-y-3 border-t border-gray-100 pt-4">
            {/* Hooks */}
            <div>
              <p className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-2">Listens to</p>
              <div className="flex flex-wrap gap-1.5">
                {plugin.hooks.length > 0
                  ? plugin.hooks.map(h => (
                      <span key={h} className="text-xs bg-indigo-50 text-indigo-700 border border-indigo-100 rounded-full px-2.5 py-0.5">
                        {HOOK_LABELS[h] || h}
                      </span>
                    ))
                  : <span className="text-xs text-gray-400">No hooks</span>
                }
              </div>
            </div>
            {/* Stats */}
            <div className="flex gap-6 text-xs text-gray-500">
              <span className="flex items-center gap-1">
                <BarChart3 size={12} />
                {plugin.trigger_count} triggers
              </span>
              {plugin.last_triggered && (
                <span className="flex items-center gap-1">
                  <Clock size={12} />
                  Last: {new Date(plugin.last_triggered).toLocaleString()}
                </span>
              )}
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="flex items-center gap-2 px-5 pb-5">
          <button
            onClick={toggle}
            disabled={busy}
            className={`flex items-center gap-1.5 px-4 py-1.5 rounded-xl text-xs font-medium transition-colors disabled:opacity-50 ${
              plugin.status === 'active'
                ? 'bg-gray-100 hover:bg-gray-200 text-gray-700'
                : 'bg-blue-600 hover:bg-blue-700 text-white'
            }`}
          >
            {plugin.status === 'active'
              ? <><PowerOff size={13} /> Disable</>
              : <><Power size={13} /> Enable</>
            }
          </button>
          <button
            onClick={() => setConfigOpen(true)}
            className="flex items-center gap-1.5 px-4 py-1.5 rounded-xl text-xs font-medium bg-gray-100 hover:bg-gray-200 text-gray-700 transition-colors"
          >
            <Settings size={13} /> Configure
          </button>
          <button
            onClick={() => onUninstall(plugin.id, plugin.name)}
            className="ml-auto flex items-center gap-1 px-3 py-1.5 rounded-xl text-xs text-red-500 hover:bg-red-50 transition-colors"
          >
            <Trash2 size={13} />
          </button>
        </div>
      </div>
    </>
  );
};

// ─── Main component ───────────────────────────────────────────────────────────

const PluginManager = () => {
  const [plugins, setPlugins] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('all'); // 'all' | 'active' | 'inactive' | 'error'

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await axios.get(`${API_BASE}/plugins`);
      setPlugins(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || 'Failed to load plugins');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const enable = async id => {
    await axios.put(`${API_BASE}/plugins/${id}/enable`);
    await load();
  };

  const disable = async id => {
    await axios.put(`${API_BASE}/plugins/${id}/disable`);
    await load();
  };

  const saveConfig = async (id, config) => {
    await axios.put(`${API_BASE}/plugins/${id}/config`, { config });
    await load();
  };

  const uninstall = async (id, name) => {
    if (!window.confirm(`Uninstall "${name}"? This cannot be undone.`)) return;
    await axios.delete(`${API_BASE}/plugins/${id}`);
    await load();
  };

  const filtered = plugins.filter(p => filter === 'all' || p.status === filter);

  const counts = {
    all:      plugins.length,
    active:   plugins.filter(p => p.status === 'active').length,
    inactive: plugins.filter(p => p.status === 'inactive').length,
    error:    plugins.filter(p => p.status === 'error').length,
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Page header */}
      <div className="bg-white border-b border-gray-200 px-6 py-5">
        <div className="max-w-4xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-indigo-100 rounded-xl flex items-center justify-center">
              <Puzzle size={22} className="text-indigo-600" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">Plugin Manager</h1>
              <p className="text-sm text-gray-500">{plugins.length} plugin{plugins.length !== 1 ? 's' : ''} installed</p>
            </div>
          </div>
          <button
            onClick={load}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-xl text-sm text-gray-700 transition-colors disabled:opacity-50"
          >
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-6 py-6">
        {/* Filter tabs */}
        <div className="flex gap-2 mb-6 flex-wrap">
          {['all', 'active', 'inactive', 'error'].map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors capitalize ${
                filter === f
                  ? 'bg-indigo-600 text-white'
                  : 'bg-white border border-gray-200 text-gray-600 hover:border-indigo-300'
              }`}
            >
              {f} <span className="opacity-70">({counts[f]})</span>
            </button>
          ))}
        </div>

        {/* Error */}
        {error && (
          <div className="flex items-center gap-2 bg-red-50 border border-red-200 rounded-xl px-4 py-3 mb-6 text-sm text-red-700">
            <AlertCircle size={16} />
            {error}
          </div>
        )}

        {/* Loading skeleton */}
        {loading && (
          <div className="space-y-4">
            {[1, 2, 3].map(i => (
              <div key={i} className="bg-white rounded-2xl border border-gray-200 p-5 animate-pulse">
                <div className="flex gap-4">
                  <div className="w-11 h-11 bg-gray-200 rounded-xl" />
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-gray-200 rounded w-1/3" />
                    <div className="h-3 bg-gray-100 rounded w-2/3" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Plugin grid */}
        {!loading && (
          <div className="space-y-4">
            {filtered.length === 0 ? (
              <div className="text-center py-16 text-gray-400">
                <Puzzle size={48} className="mx-auto mb-3 opacity-30" />
                <p className="text-sm">No plugins match this filter.</p>
              </div>
            ) : (
              filtered.map(plugin => (
                <PluginCard
                  key={plugin.id}
                  plugin={plugin}
                  onEnable={enable}
                  onDisable={disable}
                  onConfigSave={saveConfig}
                  onUninstall={uninstall}
                />
              ))
            )}
          </div>
        )}

        {/* Hook reference */}
        {!loading && (
          <div className="mt-10 bg-white border border-gray-200 rounded-2xl p-6">
            <h2 className="font-semibold text-gray-800 mb-4 flex items-center gap-2">
              <BarChart3 size={16} className="text-indigo-500" />
              Available Hooks
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                { hook: 'on_user_login',           desc: 'Fired when a user successfully logs in.' },
                { hook: 'on_channel_create',        desc: 'Fired after a new channel is created.' },
                { hook: 'on_channel_delete',        desc: 'Fired when a channel is deleted.' },
                { hook: 'on_playlist_create',       desc: 'Fired after a new playlist is created.' },
                { hook: 'on_stream_access',         desc: 'Fired each time a stream is proxied.' },
                { hook: 'on_access_code_generate',  desc: 'Fired when an access code is generated.' },
              ].map(({ hook, desc }) => (
                <div key={hook} className="bg-gray-50 rounded-xl p-3">
                  <code className="text-xs font-mono text-indigo-700 block mb-1">{hook}</code>
                  <p className="text-xs text-gray-500">{desc}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default PluginManager;
