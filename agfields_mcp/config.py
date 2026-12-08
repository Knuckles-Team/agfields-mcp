"""Configuration for the agfields-mcp connector.

Values resolve through scion-sdk settings (environment first, then the shared
config file). No credential lives here: the NASS QuickStats key is resolved
server-side by :mod:`agfields_mcp.auth` when a NASS tool runs (FR-012).
"""

from __future__ import annotations

from scion_sdk.config import setting

CONTACT_EMAIL = setting("AGFIELDS_CONTACT_EMAIL", "connectors@knuckles.team")
USER_AGENT = setting(
    "AGFIELDS_USER_AGENT",
    f"agfields-mcp/0.1 (+mailto:{CONTACT_EMAIL})",
)

#: NWS forecast/observations/alerts API (keyless).
NWS_BASE_URL = setting("AGFIELDS_NWS_BASE_URL", "https://api.weather.gov")
#: Anonymous NEXRAD Level II archive (the retired ``noaa-nexrad-level2``
#: bucket is dead: 403 since the 2025-09-01 deprecation).
NEXRAD_S3_ENDPOINT = setting(
    "AGFIELDS_NEXRAD_S3_ENDPOINT",
    "https://unidata-nexrad-level2.s3.us-east-1.amazonaws.com",
)
#: USGS 3DEP Elevation Point Query Service on The National Map (keyless).
EPQS_BASE_URL = setting("AGFIELDS_EPQS_BASE_URL", "https://epqs.nationalmap.gov")
#: NRCS geodata platform SSURGO map-unit service (keyless).
SOILS_SERVICE_URL = setting(
    "AGFIELDS_SOILS_SERVICE_URL",
    "https://apps.geo.fpac.usda.gov/nrcs-geodata/rest/services/soils/cg_soils/FeatureServer",
)
#: USDA NASS QuickStats API (free key; ``key`` query parameter).
NASS_BASE_URL = setting(
    "AGFIELDS_NASS_BASE_URL", "https://quickstats.nass.usda.gov/api"
)
#: Environment reference holding the NASS key (server-side resolution only).
NASS_API_KEY_SETTING = "AGFIELDS_NASS_API_KEY"

HTTP_TIMEOUT_SECONDS = float(setting("AGFIELDS_HTTP_TIMEOUT_SECONDS", 30.0))

# Pre-I/O bounds (FR-013): oversized requests refuse before any network call.
PROFILE_MAX_POINTS = 121  # terrain_elevation_profile sample cap
GRID_MAX_CELLS = 400  # terrain_grid_sample / flow / cut-fill cell cap (20x20)
GRID_SPACING_M_BOUNDS = (1.0, 50_000.0)  # terrain grid spacing bounds
SITE_MAX_DISTANCE_KM = 500.0  # station/radar "near" scan cap
SCAN_LIST_MAX_KEYS = 200  # S3 list page cap (max-keys)
SCAN_MAX_PAGES = 20  # nexrad_scans_for_day pagination cap
SCAN_MAX_BYTES = 24 * 1024 * 1024  # nexrad_scan_index download cap
SOILS_MAX_FEATURES = 500  # bbox query cap (service maxRecordCount is 2000)
NASS_MAX_RECORDS = 50_000  # QuickStats per-call service cap (documented)
