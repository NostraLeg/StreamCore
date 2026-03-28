"""
StreamCore Plugin Manager
Manages lifecycle, hook dispatch, and configuration of built-in and third-party plugins.
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from models import Plugin, PluginStatus, PluginEvent

logger = logging.getLogger(__name__)


class PluginManager:
    BUILTIN_PLUGINS: List[Dict[str, Any]] = [
        {
            "id": "analytics",
            "name": "Analytics",
            "description": "Track user activity, channel views, and stream statistics in real time.",
            "version": "1.0.0",
            "status": PluginStatus.ENABLED,
            "hooks": ["on_channel_view", "on_playlist_create", "on_login", "on_access_code_use"],
            "config": {"retention_days": 30, "track_ips": False},
            "is_builtin": True,
        },
        {
            "id": "epg",
            "name": "EPG (Electronic Program Guide)",
            "description": "Fetch and display TV programme schedules for IPTV channels.",
            "version": "1.0.0",
            "status": PluginStatus.ENABLED,
            "hooks": ["on_channel_create", "on_channel_list"],
            "config": {"epg_url": "", "update_interval_hours": 24, "cache_enabled": True},
            "is_builtin": True,
        },
        {
            "id": "subtitles",
            "name": "Subtitles",
            "description": "Auto-fetch and manage subtitles for VOD content.",
            "version": "1.0.0",
            "status": PluginStatus.DISABLED,
            "hooks": ["on_channel_view"],
            "config": {"languages": ["en", "fr"], "auto_fetch": True},
            "is_builtin": True,
        },
        {
            "id": "notifications",
            "name": "Notifications",
            "description": "Send email/push notifications for key system events.",
            "version": "1.0.0",
            "status": PluginStatus.ENABLED,
            "hooks": ["on_login", "on_access_code_create", "on_channel_create"],
            "config": {"email_enabled": False, "push_enabled": False, "smtp_host": ""},
            "is_builtin": True,
        },
        {
            "id": "stream_quality",
            "name": "Stream Quality Monitor",
            "description": "Monitor stream health, detect buffering, and auto-switch quality levels.",
            "version": "1.0.0",
            "status": PluginStatus.ENABLED,
            "hooks": ["on_channel_create", "on_channel_view"],
            "config": {"check_interval_seconds": 60, "alert_on_failure": True, "max_retry": 3},
            "is_builtin": True,
        },
    ]

    def __init__(self, db):
        self.db = db

    # ------------------------------------------------------------------
    # Seeding
    # ------------------------------------------------------------------

    async def seed_builtin_plugins(self) -> None:
        """Insert built-in plugins that do not yet exist in the database."""
        for plugin_data in self.BUILTIN_PLUGINS:
            existing = await self.db.plugins.find_one({"id": plugin_data["id"]})
            if not existing:
                plugin = Plugin(**plugin_data)
                await self.db.plugins.insert_one(plugin.dict())
                logger.info("Seeded built-in plugin: %s", plugin_data["name"])

    # ------------------------------------------------------------------
    # CRUD helpers
    # ------------------------------------------------------------------

    async def get_all_plugins(self) -> List[Plugin]:
        docs = await self.db.plugins.find({}).to_list(1000)
        return [Plugin(**doc) for doc in docs]

    async def get_plugin(self, plugin_id: str) -> Optional[Plugin]:
        doc = await self.db.plugins.find_one({"id": plugin_id})
        return Plugin(**doc) if doc else None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def enable_plugin(self, plugin_id: str) -> Plugin:
        plugin = await self.get_plugin(plugin_id)
        if not plugin:
            raise ValueError(f"Plugin '{plugin_id}' not found")
        await self.db.plugins.update_one(
            {"id": plugin_id},
            {"$set": {"status": PluginStatus.ENABLED.value, "enabled_at": datetime.utcnow()}},
        )
        return await self.get_plugin(plugin_id)

    async def disable_plugin(self, plugin_id: str) -> Plugin:
        plugin = await self.get_plugin(plugin_id)
        if not plugin:
            raise ValueError(f"Plugin '{plugin_id}' not found")
        await self.db.plugins.update_one(
            {"id": plugin_id},
            {"$set": {"status": PluginStatus.DISABLED.value}},
        )
        return await self.get_plugin(plugin_id)

    async def update_config(self, plugin_id: str, config: Dict[str, Any]) -> Plugin:
        plugin = await self.get_plugin(plugin_id)
        if not plugin:
            raise ValueError(f"Plugin '{plugin_id}' not found")
        merged = {**plugin.config, **config}
        await self.db.plugins.update_one(
            {"id": plugin_id},
            {"$set": {"config": merged}},
        )
        return await self.get_plugin(plugin_id)

    async def uninstall_plugin(self, plugin_id: str) -> None:
        plugin = await self.get_plugin(plugin_id)
        if not plugin:
            raise ValueError(f"Plugin '{plugin_id}' not found")
        if plugin.is_builtin:
            raise ValueError("Built-in plugins cannot be uninstalled")
        await self.db.plugins.delete_one({"id": plugin_id})

    # ------------------------------------------------------------------
    # Hook dispatch
    # ------------------------------------------------------------------

    async def dispatch_hook(self, hook_name: str, payload: Dict[str, Any]) -> List[Dict]:
        """Dispatch *hook_name* to every enabled plugin that subscribes to it."""
        results: List[Dict] = []
        plugins = await self.get_all_plugins()
        for plugin in plugins:
            if plugin.status == PluginStatus.ENABLED and hook_name in (plugin.hooks or []):
                event = PluginEvent(
                    plugin_id=plugin.id,
                    hook=hook_name,
                    payload=payload,
                    timestamp=datetime.utcnow(),
                )
                await self.db.plugin_events.insert_one(event.dict())
                results.append({"plugin": plugin.id, "hook": hook_name, "status": "dispatched"})
                logger.debug("Hook %s dispatched to plugin %s", hook_name, plugin.id)
        return results

    # ------------------------------------------------------------------
    # Analytics
    # ------------------------------------------------------------------

    async def get_analytics_events(self, limit: int = 100) -> List[PluginEvent]:
        docs = (
            await self.db.plugin_events.find({"plugin_id": "analytics"})
            .sort("timestamp", -1)
            .limit(limit)
            .to_list(limit)
        )
        return [PluginEvent(**doc) for doc in docs]
