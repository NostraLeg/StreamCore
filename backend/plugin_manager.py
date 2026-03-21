"""Plugin Manager for StreamCore Marketplace.

Handles discovery, installation, and lifecycle of plugins sourced from:
  - Git repository URLs  e.g. https://github.com/nyldn/claude-octopus.git
  - Registry shorthand   e.g. octo@nyldn-plugins
"""

import re
from typing import Dict, Any, Optional
from models import Plugin, PluginStatus

# ---------------------------------------------------------------------------
# Registry of known plugins
# Keys are the *canonical* source_url stored on the Plugin record.
# Each entry also lists the shorthand aliases (name@registry) accepted by
# the  POST /api/plugins/install  endpoint.
# ---------------------------------------------------------------------------
KNOWN_PLUGINS: Dict[str, Dict[str, Any]] = {
    "https://github.com/nyldn/claude-octopus.git": {
        "name": "Octopus",
        "slug": "claude-octopus",
        "version": "1.0.0",
        "description": (
            "Multi-source stream aggregator for StreamCore. "
            "Adds concurrent multi-stream viewing (up to 8 streams), "
            "automatic source failover, and tentacle-style routing rules "
            "so a single access-code can pull from several origins at once."
        ),
        "author": "nyldn",
        "capabilities": [
            "multi_stream",
            "stream_aggregation",
            "tentacle_routing",
            "source_failover",
        ],
        # Shorthand aliases recognised by the install endpoint
        "aliases": ["octo@nyldn-plugins", "octopus@nyldn-plugins", "claude-octopus@nyldn-plugins"],
    },
}

# Build a flat alias -> canonical_url lookup at import time
_ALIAS_INDEX: Dict[str, str] = {}
for _url, _meta in KNOWN_PLUGINS.items():
    for _alias in _meta.get("aliases", []):
        _ALIAS_INDEX[_alias.lower()] = _url


def _slug_from_url(url: str) -> str:
    name = url.rstrip("/").split("/")[-1]
    return re.sub(r"\.git$", "", name)


def resolve_source_url(ref: str) -> str:
    """Normalise *ref* to a canonical source URL.

    Accepts:
    - A full https:// URL (returned as-is)
    - A ``name@registry`` shorthand (looked up in the alias index)
    """
    ref = ref.strip()
    if ref.startswith("http://") or ref.startswith("https://"):
        return ref
    canonical = _ALIAS_INDEX.get(ref.lower())
    if canonical:
        return canonical
    raise ValueError(
        f"Unknown plugin reference '{ref}'. "
        "Use a full Git URL or a known alias such as 'octo@nyldn-plugins'."
    )


def resolve_plugin_manifest(source_url: str) -> Dict[str, Any]:
    """Return the plugin manifest for *source_url*."""
    url = source_url.strip()

    if url in KNOWN_PLUGINS:
        manifest = {k: v for k, v in KNOWN_PLUGINS[url].items() if k != "aliases"}
    else:
        slug = _slug_from_url(url)
        manifest = {
            "name": slug,
            "slug": slug,
            "version": "0.0.0",
            "description": f"Plugin installed from {url}",
            "author": "unknown",
            "capabilities": [],
        }

    manifest["source_url"] = url
    return manifest


def build_plugin(ref: str, config: Optional[Dict[str, Any]] = None) -> Plugin:
    """Create a :class:`Plugin` instance ready to be persisted.

    *ref* may be a full URL or a ``name@registry`` shorthand.
    """
    source_url = resolve_source_url(ref)
    manifest = resolve_plugin_manifest(source_url)
    return Plugin(
        **manifest,
        config=config or {},
        status=PluginStatus.ACTIVE,
    )
