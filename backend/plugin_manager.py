"""
Plugin Manager for StreamCore

Provides a plugin system that allows extending the application with plugins
that can listen to lifecycle hooks and execute custom logic.
"""

import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable, Awaitable
from motor.motor_asyncio import AsyncIOMotorDatabase

from models import Plugin, PluginStatus, PluginHook, PluginCreate

logger = logging.getLogger(__name__)

# Type alias for hook handlers
HookHandler = Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]


# ─── Built-in Plugin Definitions ────────────────────────────────────────────

BUILTIN_PLUGINS: List[Dict[str, Any]] = [
    {
        "name": "Analytics Plugin",
        "slug": "analytics",
        "version": "1.0.0",
        "description": (
            "Tracks channel views, playlist access events, and stream activity. "
            "Provides usage statistics for administrators."
        ),
        "author": "StreamCore Team",
        "hooks": [
            PluginHook.ON_STREAM_ACCESS.value,
            PluginHook.ON_PLAYLIST_CREATE.value,
            PluginHook.ON_ACCESS_CODE_GENERATE.value,
        ],
        "config": {"retention_days": 30, "track_user_agents": False},
        "config_schema": {
            "retention_days": {
                "type": "integer",
                "label": "Data Retention (days)",
                "default": 30,
                "min": 1,
                "max": 365,
            },
            "track_user_agents": {
                "type": "boolean",
                "label": "Track User Agents",
                "default": False,
            },
        },
    },
    {
        "name": "EPG Plugin",
        "slug": "epg",
        "version": "1.0.0",
        "description": (
            "Electronic Program Guide support. Fetches and caches EPG data "
            "from XMLTV sources and attaches guide information to channels."
        ),
        "author": "StreamCore Team",
        "hooks": [
            PluginHook.ON_CHANNEL_CREATE.value,
            PluginHook.ON_PLAYLIST_CREATE.value,
        ],
        "config": {"xmltv_url": "", "refresh_hours": 12, "cache_enabled": True},
        "config_schema": {
            "xmltv_url": {
                "type": "string",
                "label": "XMLTV Source URL",
                "default": "",
                "placeholder": "http://example.com/epg.xml",
            },
            "refresh_hours": {
                "type": "integer",
                "label": "Refresh Interval (hours)",
                "default": 12,
                "min": 1,
                "max": 168,
            },
            "cache_enabled": {
                "type": "boolean",
                "label": "Enable Caching",
                "default": True,
            },
        },
    },
    {
        "name": "Subtitle Plugin",
        "slug": "subtitles",
        "version": "1.0.0",
        "description": (
            "Automatic subtitle fetching and embedding. Searches OpenSubtitles "
            "and other providers for matching subtitle tracks."
        ),
        "author": "StreamCore Team",
        "hooks": [
            PluginHook.ON_CHANNEL_CREATE.value,
            PluginHook.ON_STREAM_ACCESS.value,
        ],
        "config": {
            "default_language": "en",
            "auto_fetch": False,
            "providers": ["opensubtitles"],
        },
        "config_schema": {
            "default_language": {
                "type": "string",
                "label": "Default Language",
                "default": "en",
                "placeholder": "en",
            },
            "auto_fetch": {
                "type": "boolean",
                "label": "Auto-fetch Subtitles",
                "default": False,
            },
            "providers": {
                "type": "array",
                "label": "Subtitle Providers",
                "default": ["opensubtitles"],
            },
        },
    },
    {
        "name": "Notification Plugin",
        "slug": "notifications",
        "version": "1.0.0",
        "description": (
            "Sends webhook or email notifications on key system events such as "
            "new user logins, channel additions, and access code generation."
        ),
        "author": "StreamCore Team",
        "hooks": [
            PluginHook.ON_USER_LOGIN.value,
            PluginHook.ON_CHANNEL_CREATE.value,
            PluginHook.ON_ACCESS_CODE_GENERATE.value,
        ],
        "config": {
            "webhook_url": "",
            "email_enabled": False,
            "email_to": "",
            "notify_on_login": True,
        },
        "config_schema": {
            "webhook_url": {
                "type": "string",
                "label": "Webhook URL",
                "default": "",
                "placeholder": "https://hooks.example.com/...",
            },
            "email_enabled": {
                "type": "boolean",
                "label": "Enable Email Notifications",
                "default": False,
            },
            "email_to": {
                "type": "string",
                "label": "Notification Email",
                "default": "",
                "placeholder": "admin@example.com",
            },
            "notify_on_login": {
                "type": "boolean",
                "label": "Notify on User Login",
                "default": True,
            },
        },
    },
    {
        "name": "Stream Quality Plugin",
        "slug": "stream-quality",
        "version": "1.0.0",
        "description": (
            "Monitors and reports stream quality metrics. Automatically detects "
            "buffering, resolution changes, and connection issues."
        ),
        "author": "StreamCore Team",
        "hooks": [
            PluginHook.ON_STREAM_ACCESS.value,
            PluginHook.ON_CHANNEL_CREATE.value,
        ],
        "config": {
            "check_interval_seconds": 60,
            "alert_on_failure": True,
            "quality_threshold": 480,
        },
        "config_schema": {
            "check_interval_seconds": {
                "type": "integer",
                "label": "Check Interval (seconds)",
                "default": 60,
                "min": 10,
                "max": 3600,
            },
            "alert_on_failure": {
                "type": "boolean",
                "label": "Alert on Stream Failure",
                "default": True,
            },
            "quality_threshold": {
                "type": "integer",
                "label": "Min Quality Threshold (p)",
                "default": 480,
            },
        },
    },
]


# ─── Plugin Manager ──────────────────────────────────────────────────────────

class PluginManager:
    """
    Central manager for the StreamCore plugin system.

    Responsibilities:
    - Seed built-in plugins into the database on startup.
    - Maintain an in-memory registry of active hook handlers.
    - Dispatch hook events to all active plugins that subscribe to them.
    - Provide CRUD helpers used by the API routes.
    """

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.db = db
        # In-memory handlers: hook_name -> list of async callables
        self._handlers: Dict[str, List[HookHandler]] = {}
        self._register_builtin_handlers()

    # ── Built-in hook handlers ────────────────────────────────────────────

    def _register_builtin_handlers(self) -> None:
        """Register default (no-op + logging) handlers for all known hooks."""
        for hook in PluginHook:
            self._handlers[hook.value] = []

    # ── Startup ───────────────────────────────────────────────────────────

    async def seed_builtin_plugins(self, admin_user_id: str) -> None:
        """
        Ensure all built-in plugins exist in the database.
        Called once during application startup.
        """
        for plugin_def in BUILTIN_PLUGINS:
            existing = await self.db.plugins.find_one({"slug": plugin_def["slug"]})
            if not existing:
                plugin = Plugin(
                    **plugin_def,
                    status=PluginStatus.INACTIVE,
                    installed_by=admin_user_id,
                )
                await self.db.plugins.insert_one(plugin.dict())
                logger.info("Seeded built-in plugin: %s", plugin.slug)

    # ── Event dispatch ────────────────────────────────────────────────────

    async def dispatch(
        self,
        hook: str,
        payload: Dict[str, Any],
        triggered_by: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Fire a hook event and collect results from all active plugins
        that subscribe to it.

        Returns a list of result dicts, one per triggered plugin.
        """
        results: List[Dict[str, Any]] = []

        active_plugins = await self.db.plugins.find(
            {"status": PluginStatus.ACTIVE.value, "hooks": hook}
        ).to_list(100)

        for plugin_doc in active_plugins:
            plugin = Plugin(**plugin_doc)
            try:
                result = await self._execute_plugin(plugin, hook, payload)
                results.append({"plugin": plugin.slug, "result": result})

                # Update stats
                await self.db.plugins.update_one(
                    {"id": plugin.id},
                    {
                        "$inc": {"trigger_count": 1},
                        "$set": {"last_triggered": datetime.utcnow()},
                    },
                )
            except Exception as exc:
                logger.error(
                    "Plugin %s raised an error on hook %s: %s",
                    plugin.slug, hook, exc,
                )
                await self.db.plugins.update_one(
                    {"id": plugin.id},
                    {
                        "$set": {
                            "status": PluginStatus.ERROR.value,
                            "error_message": str(exc),
                        }
                    },
                )
                results.append({"plugin": plugin.slug, "error": str(exc)})

        return results

    async def _execute_plugin(
        self,
        plugin: Plugin,
        hook: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute a single plugin's logic for the given hook.

        Built-in plugins are handled with simple internal logic here.
        External / user-installed plugins could be loaded dynamically.
        """
        handler_map = {
            "analytics": self._handle_analytics,
            "epg": self._handle_epg,
            "subtitles": self._handle_subtitles,
            "notifications": self._handle_notifications,
            "stream-quality": self._handle_stream_quality,
        }

        handler = handler_map.get(plugin.slug)
        if handler:
            return await handler(hook, payload, plugin.config)

        # Unknown plugin — log and return
        logger.debug("No handler for plugin %s; skipping.", plugin.slug)
        return {"status": "skipped", "reason": "no handler registered"}

    # ── Built-in plugin handlers ──────────────────────────────────────────

    async def _handle_analytics(
        self,
        hook: str,
        payload: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Dict[str, Any]:
        event = {
            "hook": hook,
            "timestamp": datetime.utcnow().isoformat(),
            "payload_keys": list(payload.keys()),
        }
        await self.db.analytics_events.insert_one(event)
        return {"status": "recorded", "hook": hook}

    async def _handle_epg(
        self,
        hook: str,
        payload: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Dict[str, Any]:
        xmltv_url = config.get("xmltv_url", "")
        if not xmltv_url:
            return {"status": "skipped", "reason": "no XMLTV URL configured"}
        # Real implementation would fetch & parse XMLTV data here
        return {"status": "ok", "epg_url": xmltv_url}

    async def _handle_subtitles(
        self,
        hook: str,
        payload: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not config.get("auto_fetch", False):
            return {"status": "skipped", "reason": "auto-fetch disabled"}
        language = config.get("default_language", "en")
        # Real implementation would query subtitle providers here
        return {"status": "ok", "language": language}

    async def _handle_notifications(
        self,
        hook: str,
        payload: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Dict[str, Any]:
        webhook_url = config.get("webhook_url", "")
        if not webhook_url:
            return {"status": "skipped", "reason": "no webhook URL configured"}
        # Real implementation would POST to the webhook URL here
        return {"status": "queued", "webhook": webhook_url, "hook": hook}

    async def _handle_stream_quality(
        self,
        hook: str,
        payload: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Dict[str, Any]:
        threshold = config.get("quality_threshold", 480)
        # Real implementation would probe the stream URL here
        return {"status": "ok", "threshold": threshold}

    # ── CRUD helpers ──────────────────────────────────────────────────────

    async def get_all_plugins(self) -> List[Plugin]:
        docs = await self.db.plugins.find({}).to_list(1000)
        return [Plugin(**d) for d in docs]

    async def get_plugin(self, plugin_id: str) -> Optional[Plugin]:
        doc = await self.db.plugins.find_one({"id": plugin_id})
        return Plugin(**doc) if doc else None

    async def install_plugin(
        self, plugin_data: PluginCreate, installed_by: str
    ) -> Plugin:
        existing = await self.db.plugins.find_one({"slug": plugin_data.slug})
        if existing:
            raise ValueError(f"Plugin with slug '{plugin_data.slug}' is already installed")

        plugin = Plugin(**plugin_data.dict(), installed_by=installed_by)
        await self.db.plugins.insert_one(plugin.dict())
        logger.info("Installed plugin: %s", plugin.slug)
        return plugin

    async def enable_plugin(self, plugin_id: str) -> Optional[Plugin]:
        result = await self.db.plugins.update_one(
            {"id": plugin_id},
            {"$set": {"status": PluginStatus.ACTIVE.value, "error_message": None}},
        )
        if result.matched_count == 0:
            return None
        return await self.get_plugin(plugin_id)

    async def disable_plugin(self, plugin_id: str) -> Optional[Plugin]:
        result = await self.db.plugins.update_one(
            {"id": plugin_id},
            {"$set": {"status": PluginStatus.INACTIVE.value}},
        )
        if result.matched_count == 0:
            return None
        return await self.get_plugin(plugin_id)

    async def update_plugin_config(
        self, plugin_id: str, config: Dict[str, Any]
    ) -> Optional[Plugin]:
        result = await self.db.plugins.update_one(
            {"id": plugin_id},
            {"$set": {"config": config}},
        )
        if result.matched_count == 0:
            return None
        return await self.get_plugin(plugin_id)

    async def uninstall_plugin(self, plugin_id: str) -> bool:
        result = await self.db.plugins.delete_one({"id": plugin_id})
        return result.deleted_count > 0

    async def get_analytics_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieve recent analytics events recorded by the analytics plugin."""
        docs = await self.db.analytics_events.find(
            {}, {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        return docs
