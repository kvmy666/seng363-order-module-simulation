# Baseline verification without the flash sale

The flash-sale experiments are intentionally overloaded for some capacities, so they are not a check of the M/M/c formulas. This verification disables the flash window and compares 25 independent 60-minute runs per configuration with rho = lambda/(c*mu) and the Erlang-C steady-state mean wait Wq.

The c = 5 baseline (rho = 0.6667) is the primary check because it is well below capacity. The c = 4 baseline (rho = 0.8333) is a second, higher-load check.

| c | Simulated utilization | 95% CI | Theoretical rho | Rel. error util. | Simulated mean wait (s) | 95% CI (s) | Analytical Wq (s) | Rel. error wait |
|---|---|---|---|---|---|---|---|---|
| 5 | 0.6631 | 0.0129 | 0.6667 | -0.53% | 2.077 | 0.340 | 1.960 | +5.98% |
| 4 | 0.8276 | 0.0163 | 0.8333 | -0.68% | 9.126 | 1.555 | 9.866 | -7.50% |

`relative_error = (simulated - theoretical) / theoretical * 100%`. Waits are in seconds; analytical Wq is converted from minutes to seconds. Because every run starts empty and idle, simulated mean waits are expected to be close to or slightly below the steady-state Wq; deviations within the reported 95% CI are consistent with sampling noise. Utilization is time-weighted over the whole [0, 60] minute horizon.
