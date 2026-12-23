# Demand model

The project specification (printed pp. 3–4) defines independent NHPPs, a triangular 12-hour baseline, 85% cars and 15% trucks, and strictly downstream OD destinations. Rates and OD probabilities in demand.yaml are synthetic, not measured. Ferdis has the largest inflow; other entrances have smaller positive flows. Each downstream ramp has equal weight except Sharif, which has twice the weight as an illustrative Tehran-bound preference. The terminal boundary is not a sampled ramp destination. These assumptions require calibration and sensitivity analysis.

Exact thinning: draw a Poisson candidate count with mean peak rate times duration, sample uniform candidate times, and accept independently with probability instantaneous rate / peak rate. The expected count is 6(min+max) for 12 hours. Independent seed streams per entrance and separate streams for timing and marks support reproducibility. Generated events are not physical merges; merged_s remains unset until the ramp engine is implemented.

Driver reaction is sampled by rejection from a normal distribution restricted to [0.2,3] seconds. Headway 1.5 s and standstill gap 2 m are provisional configurable assumptions. Vehicle acceleration/braking ranges are provisional readings of the specification table and should be checked against its rendered typography before final calibration.

Run `python -m experiments.validate_demand` for 200 arrival-count replications per entrance and rate plots. These are demand diagnostics only, not accident or delay results.
