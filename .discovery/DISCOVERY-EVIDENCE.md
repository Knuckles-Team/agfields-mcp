# Discovery evidence — agfields-mcp (bounded live probes, 2026-12-07)

All probes keyless unless noted. Files here are evidence; hashes bind them.
SHA-256 of each evidence file:

| File | SHA-256 | Size/notes |
|---|---|---|
| `nws-openapi.json` | `ae478b69cdac6449e3b834dca636300f830dde552ac6abc180b1d5e82e2f1d35` | 122,897 B, 69 paths |
| `nws_forecast_daily.json` | `ab3a93c2d23d2b7eb581a4e6d80258dc1c02ad8ae3cfd7cd63fbf8d83ae9b64b` | 200 @ /gridpoints/MEG/40,74/forecast |
| `nws_forecast_hourly.json` | `f828ef2c41a78969e93c8d153074076f4ef74a82b5ae762d85da981d84b8d970` | 200, 163,235 B |
| `nws_obs_latest.json` | `38c432454bcd44ccb82a598c081c5f33235f4877a9e186b29b04c708c5ec7805` | 200 @ /stations/KMEM/observations/latest (8 °C) |
| `nws_stations_near.json` | `54b67489428dcc04e4ea22ffa86ad563e793c64a000f3b059afc446b0c4362b4` | 200, 28 features (KAWM 23 km, KMEM 30 km, KUTA 73 km) |
| `nws_alerts_zone.json` | `d2bbefc065d65a749ac6032c42cec36c120712432f5fc2fc1960d4c21bf3e412` | 200 @ /alerts/active?zone=ARZ051 |
| `nws_radar_stations.json` | `be7f38e40b04ac6cfbde9d39f391d360cda4920ee56c698b74c5e609f1404ecf` | 200, 510,616 B, 208 features (includes TDWR — filter WSR-88D) |
| `nexrad_unidata_list.xml` | `1d034409cbbc90309efdeb5ee28afb6bbe5c6197380d12b7414285a2ac2de9f3` | 200 list ?prefix=2026/12/07/KNQA/ |
| `KNQA20261207_000225_V06` | `72f6995f5cdef9faa0a5866397364098787750fe297d63c7ef3f08887333e8a7` | 6,149,925 B sample; AR2 parse verified (AR2-NEXRAD-VERIFIED.md) |
| `epqs_pt.json` | `0c85f72ba4d102407931bc99ce6ad3382fffa4798183ace7b7b05a7cda7a4273` | 200 /v1/json x=-90.1094 y=35.3034 → 59.310794830 m, rasterId 19215, resolution 1, wkid 4326 |
| `epqs_root.html` | `6ffacf4e1d2f209240b73d2436e6338752184b8072db9ec1973cedf4909442af` | 200 root (560 B) |
| `fpac_query.json` | `aa26fb115244ff335e82452f8a3cccf012f2f632b8607eeac604daf43268b325` | 200 point query Osceola AR → 1 feature (muname "Water", areasymbol TN157, mukey 567324) |
| `fpac_l0.json` | `4e38a93be97169d3842e2f8a10e311aeb9aadde57d77ac55fa3431f5b831ccf1` | layer 0 MUPolygon, 14 fields, maxRecordCount 2000 |
| `fpac_cg_soils.json` | `99fdbaba18265f76b981ae0f742d963a6ba774a3f3e1b2b6654351fe70de0325` | FeatureServer root, description cites USDA NRCS SSURGO |
| `fpac_services.json` | `becdf5baa25e869c54cfe57e54bcd0f9622f519051bba60df6ce18b9874a6dd8` | root catalog 197 B, 0 services (direct service paths work) |
| `nass_apiGET_dummy.json` | `4dfa356f373817f33b99fe8fcc39bb9b0832d1c289852707932285464e26faae` | **401** `{"error":["unauthorized"]}` @ /api/api_GET/?key=DUMMYKEY — auth posture verified |
| `nass_api_page.html` | `6e655027b3801414367b117985338459c532e9252efefadfeb54f0ca9b62da13` | official docs page; endpoints api_GET, get_counts, get_param_values |
| `usgs_lidar_public_list.xml` | `69c4459f368288671812c1e260a1df1a12dec594863d27d33bcdae82168b80a1` | 200 anonymous list s3://usgs-lidar-public (per-project prefixes) |
| `tnm_services.json` | `75292e54a303ee5ffb9ecca6de8f5271be4b9fbafe257ec21aa73d6dd2583b0e` | basemap.nationalmap.gov catalog: 4 services only (basemap tiles) |

## Pinned endpoints (V1)

| Service | Base | Auth | Notes |
|---|---|---|---|
| NWS | `https://api.weather.gov` | none | chain `/points/{lat},{lon}` → properties.gridId/gridX/gridY → `/gridpoints/{wfo}/{x},{y}/forecast[...]`; `/points/.../stations` 301s → use gridpoints stations; alerts: `area` = state enum, `zone` = NWS zone (county), `point` = lat,lon; `/stations?bbox=` invalid (400) |
| NEXRAD archive | `https://unidata-nexrad-level2.s3.us-east-1.amazonaws.com` (anonymous) | none | keys `YYYY/MM/DD/SITE/SITE_YYYYMMDD_HHMMSS_V06`; old `noaa-nexrad-level2` bucket DEAD (403, deprecated 2025-09-01); AR2 format per AR2-NEXRAD-VERIFIED.md |
| NEXRAD chunks (real-time) | `unidata-nexrad-level2-chunks` | none | not used in V1 tools |
| USGS 3DEP EPQS | `https://epqs.nationalmap.gov` | none | `/v1/json?x={lon}&y={lat}&units={Meters|Feet}`; old `epqs.usgs.gov` DNS-dead |
| USGS 3DEP lidar AWS | `s3://usgs-lidar-public` (anon) / `s3://usgs-lidar` (Requester-Pays) | none / payer | EPT + raw LAZ per project prefix; V1: coverage listing only, heavy processing QUEUED |
| NRCS soils | `https://apps.geo.fpac.usda.gov/nrcs-geodata/rest/services/soils/cg_soils/FeatureServer/0` | none | MUPolygon (SSURGO map units); old `rest.nrcs.usda.gov` DNS-dead; arcgis.com mirrors are county clips (empty outside extent) — rejected |
| NASS QuickStats | `https://quickstats.nass.usda.gov/api` | **key** (`key` query param; free key via ToS form) | `api_GET/`, `get_counts/`, `get_param_values/`; env ref `AGFIELDS_NASS_API_KEY`; 401 `{"error":["unauthorized"]}` without valid key |

## Rejected / dead (evidence kept)

- `noaa-nexrad-level2` S3: 403 AccessDenied on list/get/HEAD (aws_registry_noaa_nexrad.html).
- `epqs.usgs.gov`, `rest.nrcs.usda.gov`, `api.nass.usda.gov`: DNS FAIL from build host.
- `apps.nationalmap.gov/arc/rest/services`: SPA HTML, not REST.
- `registry.opendata.aws/3dep/`: 404 (correct slug is `usgs-lidar`).
- `services.arcgis.com/rD2ylXRs80UroD90/.../Soils_NRCS`: extent is a Wisconsin county clip; 0 features at AR/IA test points.
- `services1.arcgis.com/b6rkZNtCd6Mx2gvB/.../Soil`: 0 features at test point.
- `websoilsurvey.nrcs.usda.gov/arcgis/rest`: 404.
