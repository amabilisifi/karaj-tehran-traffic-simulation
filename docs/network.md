# Phase 2 — Highway geometry

Source: course project specification, Table 1 and interchange rules (printed pp. 1–3). Coordinates and ramp lane counts are baseline assumptions, not surveyed measurements. The eastbound road spans 32 km with nine segments. There are nine independent entrances and nine independent exits. Vardavard has two connecting lanes in each direction; all other ramps have one. Sharif is exit-only at 31.5 km. Fath and Lashkari are excluded.

Each ramp is a separate directed connection with a stable ID for future independent arrival streams and FIFO queues. Bakeri uses the explicitly permitted simplified independent entrance and exit. Actual turning movements and locations still require map verification. Lane zero is rightmost; connecting lanes are assumed rightmost. Segments are half-open; the lane drop occurs at 29 km. The terminal boundary at 32 km is a separate sink, not a physical ramp; its treatment in demand and missed-exit accounting must be specified in later phases. Same-position and upstream destinations are excluded. Ramp lengths, merge zones and lane-drop maneuver dynamics are not specified here and will be implemented in later phases.

Run `python -m pytest -q` and `python -m experiments.plot_network` from the repository root.
