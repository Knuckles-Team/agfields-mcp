# NEXRAD AR2 (Archive II, V06) — empirical verification notes (2026-12-07)

Sample: `KNQA20261207_000225_V06` from `s3://unidata-nexrad-level2` key
`2026/12/07/KNQA/KNQA20261207_000225_V06` (anonymous GET, 200), 6,149,925 bytes,
sha256 `72f6995f5cdef9faa0a5866397364098787750fe297d63c7ef3f08887333e8a7`.

Old bucket `noaa-nexrad-level2` is DEAD (403 AccessDenied on list/get/HEAD;
deprecated 2025-09-01 per awslabs/open-data-registry). Current: `unidata-nexrad-level2`
(us-east-1, anonymous), layout `YYYY/MM/DD/SITE/SITE_YYYYMMDD_HHMMSS_V06`.
Real-time chunks: `unidata-nexrad-level2-chunks`.

## Layout (all verified against the sample)

- VOLUME_HEADER 24 bytes `>9s3sII4s`: tape `AR2V0006.`, extension `522`,
  date I, time I, icao 4s.
- COMPRESSION_RECORD 12 bytes at offset 24; bytes [4:6] == `BZ` mark bzip2.
- Multi-stream bzip2: first stream at offset 28; each subsequent stream is
  preceded by a 4-byte control word (skip 4 bytes per stream). Sample: 67 streams.
- Strip the first 12 bytes of the decompressed buffer -> 2432-byte records
  (sample: 60,801,652 bytes of records).
- MSG_HEADER `>HBBHHIHH` (16 bytes): size H, channels B, type B, seq_id H,
  date H, ms I, segments H, seg_num H. (The ms field is the 4-byte `I`; an
  earlier draft transposed it to `H`, which cannot hold a full day of
  milliseconds — the description above is the verified truth.)
- Record advance: type 31 -> `16 + size*2 - 4`; type 29 -> `16 + size`
  (or `(segments<<16)|seg_num` when size == 65535); any other type -> `+2432`
  (fixed record; includes all-zero filler records). Sample walk consumed the
  whole buffer: 8,057 records, types {31: 7920, 0: 121 filler, 15: 5, 18: 4,
  2: 4, 3: 1, 5: 1 (VCP), 32: 1}.

## Time semantics (verified two ways)

- `date` (volume header + MSG_31 collect_date): day count with 1970-01-01 as
  day 1, i.e. Python `(target - 1970-01-01).days + 1`. Decode: `days = date - 1`.
- `time` (volume header + MSG_31 collect_ms): **milliseconds** since midnight
  UTC (NOT seconds — pyart divides collect_ms by 1000.0).
- observation = `1970-01-01 + timedelta(days=date-1, milliseconds=time_ms)`.
- Sample: date=20795, time=145864 -> `2026-12-07T00:02:25.864` == filename
  `20261207_000225` (exact match). Consecutive MSG_31 collect_ms 145864,
  145908, 145948 (~42 ms apart, consistent with antenna rotation).

## MSG_31 (radial) header — payload offsets (payload starts at record+16)

`id` 4s @0; `collect_ms` I @4; `collect_date` H @8; `azimuth_number` H @10;
`azimuth_angle` f @12 (degrees, scale 1.0); `compress_flag` B @16; `spare` B @17;
`radial_length` H @18; `azimuth_resolution` B @20; `radial_status` B @21;
`elevation_number` B @22; `cut_sector` B @23; `elevation_angle` f @24 (degrees);
`radial_blanking` B @28; `azimuth_mode` b @29; `block_count` H @30;
`block_pointer_1..3` I @32/36/40 = Volume/Elevation/Radial Data Constants
(NOT moments — ignore for indexing); `block_pointer_4..10` I @44..68 =
moments REF, VEL, SW, ZDR, PHI, RHO, CFP (0 = moment absent).

Sample radial 1: elevation_number 1, azimuth 309.25 deg, elevation 0.4 deg.
Sample moment blocks (name read at ptr+1..ptr+4): REF ngates=1832
first_gate=2125 gate_spacing=250 (full ~460 km range); ZDR/PHI/RHO ngates=1192
(~300 km, dual-pol reduced range); this VCP has no VEL/SW/CFP blocks.

## GENERIC_DATA_BLOCK (moment data, 28-byte header)

`>1s3sI H h h h h B B f f`: block_type B, data_name 3s @1, reserved I @4,
ngates H @8, first_gate h @10, gate_spacing h @12, thresh h @14, snr_thres h
@16, flags B @18, word_size B @19, scale f @20, offset f @24, then
ngates*word_size data bytes. Calibration: value = data*scale + offset
(8-bit word_size=1 typical; msg31 angles already in degrees).

## MSG_5 (VCP)

MSG_5 header after MSG_HEADER; `num_cuts` B; then num_cuts * MSG_5_ELEV
(18 bytes each: wave_type, polarization, freq, ibyte, iword, ibit, calib,
elevation_angle f, elevation_num, elevation_angle_2?, ...). Sufficient for
the index: report VCP presence + cut count + elevation angles.

## Index tool design consequence (`nexrad_scan_index`)

Walk records; count by type; for MSG_31 collect time range (min/max collect
ms), elevation numbers seen, azimuth coverage, and per-elevation moment block
inventory (name/ngates/spacing from first radial of each elevation). Timestamps
from filename AND volume header agree — use volume-header decode, cross-check
filename. No moment-value decoding in V1 (deferred rainfall estimate -> queued
spec row).
