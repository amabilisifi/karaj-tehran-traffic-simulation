# Phase 8 — Initial validation and performance

The common posted speed is now the free-flow delay reference, independent of driver desired speed. Per-segment limits remain future work. A sorted lane index replaces repeated full-traffic neighbor scans in lane decisions and longitudinal updates. Conflict arbitration maintains the index after each accepted move. Query complexity is logarithmic after sorting; insertion/removal is linear. This is not a Numba implementation or a whole-engine speedup claim.

## Assignment validation coverage (page 10)

| Requirement | Test evidence |
|---|---|
| Free motion | test_free, test_free_motion_convergence |
| Following | test_equilibrium |
| Delayed braking | test_delayed_braking |
| Lane change | test_overtake, test_unsafe |
| Ramp | test_fifo |
| Collision and clearance | test_incident_lifecycle |
| Conservation | test_integration_conservation_and_reproducibility |
| Time-step sensitivity | test_time_step_conservation, experiments.validate_engine |

35 tests passed. The paired 60-second seed-42 run has identical demand (71), but mean delay differs by 0.345 s; no completed trips or incidents. This is a smoke comparison, not proof of convergence. Noise innovations differ across time steps. The isolated 2000-vehicle benchmark checks exact neighbor equality and measures scan vs indexed lookup, including index construction. Timing is machine-dependent.

Remaining blockers: full-horizon profiling and optimization, swept collision detection, incident clearance/restart behavior, lane-history fidelity, fixed trajectory cohort, per-ramp reporting, sensitivity experiments and calibration. Do not launch the full grid yet.
