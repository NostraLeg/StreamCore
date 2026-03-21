import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";

const API = process.env.REACT_APP_BACKEND_URL || "http://localhost:8001";

const STATUS_COLORS = {
  active: "bg-green-600",
  inactive: "bg-yellow-600",
  error: "bg-red-600",
};

const FEATURED = [
  {
    ref: "octo@nyldn-plugins",
    name: "Octopus",
    author: "nyldn",
    description:
      "Multi-source stream aggregator. Up to 8 concurrent streams, automatic source failover, and tentacle-style routing rules.",
    capabilities: ["multi_stream", "stream_aggregation", "tentacle_routing", "source_failover"],
  },
];

export default function PluginMarketplace() {
  const [plugins, setPlugins] = useState([]);
  const [loading, setLoading] = useState(true);
  const [installing, setInstalling] = useState(false);
  const [ref, setRef] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const token = localStorage.getItem("token");
  const headers = { Authorization: `Bearer ${token}` };

  const fetchPlugins = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/api/plugins`, { headers });
      setPlugins(data);
    } catch {
      // non-admin users won't see this page; silently ignore
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchPlugins();
  }, [fetchPlugins]);

  const installPlugin = async (pluginRef) => {
    setError("");
    setSuccess("");
    setInstalling(true);
    try {
      const { data } = await axios.post(
        `${API}/api/plugins/install`,
        { ref: pluginRef },
        { headers }
      );
      setSuccess(`Installed "${data.name}" v${data.version} successfully.`);
      setRef("");
      fetchPlugins();
    } catch (err) {
      setError(err.response?.data?.detail || "Installation failed.");
    } finally {
      setInstalling(false);
    }
  };

  const togglePlugin = async (id) => {
    try {
      const { data } = await axios.put(`${API}/api/plugins/${id}/toggle`, {}, { headers });
      setPlugins((prev) => prev.map((p) => (p.id === id ? data : p)));
    } catch (err) {
      setError(err.response?.data?.detail || "Toggle failed.");
    }
  };

  const uninstallPlugin = async (id, name) => {
    if (!window.confirm(`Uninstall "${name}"?`)) return;
    try {
      await axios.delete(`${API}/api/plugins/${id}`, { headers });
      setPlugins((prev) => prev.filter((p) => p.id !== id));
      setSuccess(`"${name}" uninstalled.`);
    } catch (err) {
      setError(err.response?.data?.detail || "Uninstall failed.");
    }
  };

  const isInstalled = (pluginRef) =>
    plugins.some(
      (p) =>
        p.slug === pluginRef.split("@")[0] ||
        p.source_url.includes(pluginRef.split("@")[0])
    );

  return (
    <div className="min-h-screen bg-gray-900 p-6 text-white">
      <h2 className="text-3xl font-bold mb-1">Plugin Marketplace</h2>
      <p className="text-gray-400 mb-6">
        Extend StreamCore with community plugins. Install by shorthand{" "}
        <code className="bg-gray-700 px-1 rounded">name@registry</code> or full Git URL.
      </p>

      {/* Feedback */}
      {error && (
        <div className="mb-4 bg-red-900 border border-red-700 text-red-200 px-4 py-3 rounded">
          {error}
        </div>
      )}
      {success && (
        <div className="mb-4 bg-green-900 border border-green-700 text-green-200 px-4 py-3 rounded">
          {success}
        </div>
      )}

      {/* Install form */}
      <div className="bg-gray-800 rounded-lg p-5 mb-8 border border-gray-700">
        <h3 className="text-lg font-semibold mb-3">Install a Plugin</h3>
        <div className="flex gap-3">
          <input
            type="text"
            value={ref}
            onChange={(e) => setRef(e.target.value)}
            placeholder="octo@nyldn-plugins  or  https://github.com/…/plugin.git"
            className="flex-1 bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white placeholder-gray-400 focus:outline-none focus:border-blue-500"
          />
          <button
            onClick={() => installPlugin(ref.trim())}
            disabled={!ref.trim() || installing}
            className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 px-5 py-2 rounded font-semibold transition-colors"
          >
            {installing ? "Installing…" : "Install"}
          </button>
        </div>
      </div>

      {/* Featured plugins */}
      <h3 className="text-xl font-semibold mb-4">Featured</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-10">
        {FEATURED.map((fp) => {
          const installed = isInstalled(fp.ref);
          return (
            <div
              key={fp.ref}
              className="bg-gray-800 border border-gray-700 rounded-lg p-5 flex flex-col gap-3"
            >
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-lg font-bold">{fp.name}</p>
                  <p className="text-sm text-gray-400">by {fp.author}</p>
                </div>
                {installed ? (
                  <span className="text-xs bg-green-700 px-2 py-1 rounded">Installed</span>
                ) : (
                  <button
                    onClick={() => installPlugin(fp.ref)}
                    disabled={installing}
                    className="text-sm bg-blue-600 hover:bg-blue-700 disabled:opacity-50 px-3 py-1 rounded transition-colors"
                  >
                    Install
                  </button>
                )}
              </div>
              <p className="text-gray-300 text-sm">{fp.description}</p>
              <div className="flex flex-wrap gap-2">
                {fp.capabilities.map((cap) => (
                  <span key={cap} className="text-xs bg-gray-700 px-2 py-1 rounded text-gray-300">
                    {cap}
                  </span>
                ))}
              </div>
              <p className="text-xs text-gray-500">
                <code>{fp.ref}</code>
              </p>
            </div>
          );
        })}
      </div>

      {/* Installed plugins */}
      <h3 className="text-xl font-semibold mb-4">Installed Plugins</h3>
      {loading ? (
        <div className="text-gray-400">Loading…</div>
      ) : plugins.length === 0 ? (
        <div className="text-gray-500 italic">No plugins installed yet.</div>
      ) : (
        <div className="space-y-3">
          {plugins.map((p) => (
            <div
              key={p.id}
              className="bg-gray-800 border border-gray-700 rounded-lg p-4 flex items-center justify-between gap-4"
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-3 mb-1">
                  <span className="font-semibold">{p.name}</span>
                  <span className="text-xs text-gray-400">v{p.version}</span>
                  <span
                    className={`text-xs px-2 py-0.5 rounded text-white ${STATUS_COLORS[p.status] || "bg-gray-600"}`}
                  >
                    {p.status}
                  </span>
                </div>
                <p className="text-sm text-gray-400 truncate">{p.description}</p>
                <div className="flex flex-wrap gap-1 mt-2">
                  {p.capabilities.map((cap) => (
                    <span key={cap} className="text-xs bg-gray-700 px-1.5 py-0.5 rounded text-gray-300">
                      {cap}
                    </span>
                  ))}
                </div>
              </div>
              <div className="flex gap-2 shrink-0">
                <button
                  onClick={() => togglePlugin(p.id)}
                  className={`text-sm px-3 py-1.5 rounded transition-colors ${
                    p.status === "active"
                      ? "bg-yellow-700 hover:bg-yellow-600"
                      : "bg-green-700 hover:bg-green-600"
                  }`}
                >
                  {p.status === "active" ? "Disable" : "Enable"}
                </button>
                <button
                  onClick={() => uninstallPlugin(p.id, p.name)}
                  className="text-sm bg-red-700 hover:bg-red-600 px-3 py-1.5 rounded transition-colors"
                >
                  Remove
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
