# Simulation architecture

Source: course project specification, printed pp. 1–11. This is a design, not validated simulation output.

## Requirements and verification matrix

| Requirement | Component | Acceptance evidence |
|---|---|---|
| Directed 32 km corridor, nine segments, independent ramps | network | topology and lane-count tests; map audit |
| Independent time-varying Poisson arrivals at every entrance | arrivals | integrated intensity and count variance tests |
| Downstream-only destination probabilities | demand | normalized OD rows and route tests |
| Cars and trucks with sampled characteristics | vehicles | distribution and SI-unit tests |
| IDM with delayed perception | idm | free flow, following and reaction tests |
| MOBIL and mandatory exit preparation | mobil | incentive, safety and adjacent-lane tests |
| FIFO ramp queues and safe merges | ramps | conservation and blocked-merge tests |
| Geometric collisions, lane closure and clearance | incidents | overlap and clearance tests |
| Speed control, cameras and stochastic noise | enforcement | controlled scenario tests |
| Hybrid event/continuous engine | simulation | event ordering and time-step convergence |
| Delay including queued and unfinished vehicles | metrics | accounting and censoring tests |
| Calibration and scenario comparison | experiments | independent seeds, uncertainty and raw output |
| Constrained grid search | optimization | complete grid, feasibility and confidence intervals |

## Design decisions

Use SI units internally. Store front-bumper positions, with net gap equal to leader front minus leader length minus follower front. Lane zero is rightmost. Use stable vehicle IDs and structure-of-arrays storage for numerical kernels; avoid a Python object per vehicle per step. Maintain lane-ordered indices for neighbor lookup. Keep ramp queues separate from mainline arrays. Record generation, admission, exit and incident times independently.

Use a priority queue for arrival and clearance events, and fixed integration boundaries at 0.5 s. Split integration at intervening event times when necessary; process equal-time events in deterministic order (clearance, arrivals, then merge attempts). Compute accelerations and lane-change proposals from a common snapshot, resolve conflicts deterministically, then integrate and detect overlaps before removing vehicles. Do not silently clamp positions to avoid collisions. Preserve history sufficient for the maximum sampled reaction time; interpolate past observations rather than simply scaling current acceleration. Use 0.25 s for convergence checks.

Use NumPy SeedSequence with stable integer identifiers for replication and independent streams for each entrance, vehicle attributes, destinations, noise and incidents. Reuse replication seeds across policies for paired comparisons, while keeping replications independent. Record seed, configuration hash and code revision in every result. Parallelize replications, not individual vehicle updates, initially; benchmark before large grid runs.

## Scientific references to verify

- Treiber, Hennecke & Helbing (2000), Congested traffic states in empirical observations and microscopic simulations, Physical Review E 62, 1805–1824. https://doi.org/10.1103/PhysRevE.62.1805
- Kesting, Treiber & Helbing (2007), General lane-changing model MOBIL for car-following models, Transportation Research Record 1999, 86–94. https://doi.org/10.3141/1999-10
- Lewis & Shedler (1979), Simulation of nonhomogeneous Poisson processes by thinning, Naval Research Logistics Quarterly 26, 403–413. https://doi.org/10.1002/nav.3800260304

These are bibliographic starting points; external full texts and traffic counts have not yet been retrieved. The assignment's equations and parameters take precedence over generic literature defaults.

## Open issues

- Verify real ramp geometry and permitted movements, especially Bakeri, Sattari and Jenah. The assignment distances are model coordinates, not surveyed chainage.
- Obtain entrance-specific counts and OD evidence; otherwise label synthetic demand explicitly and test sensitivity.
- Resolve inconsistent accident-rate limits in the brief; provisionally use the stricter 2/hour and report the 3/hour alternative.
- Define missed-exit handling and unfinished-trip delay estimator explicitly before implementing metrics; never drop vehicles.
- Confirm camera locations, compliance and calibration targets; distinguish assumed from observed parameters.
