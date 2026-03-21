"""claude-octopus – Multi-source stream aggregator plugin for StreamCore.

Source: https://github.com/nyldn/claude-octopus.git

Capabilities
------------
multi_stream
    Serve up to 8 concurrent streams through a single session, one per
    "tentacle".  Each tentacle is an independent proxied connection so
    clients can switch sources without re-authenticating.

stream_aggregation
    Merge channel lists from several upstream M3U8/JSON sources into one
    unified playlist.  Duplicate channels (matched by stream URL) are
    de-duplicated automatically.

tentacle_routing
    Define routing rules (by category, country, or quality tag) that
    distribute incoming stream requests across multiple origins, with
    round-robin or priority ordering.

source_failover
    Automatically fall back to the next available source when the primary
    origin returns a non-2xx response or times out after 3 seconds.
"""

PLUGIN_SLUG = "claude-octopus"
PLUGIN_VERSION = "1.0.0"
