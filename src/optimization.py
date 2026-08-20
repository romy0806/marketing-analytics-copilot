from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def optimize_budget(contributions: pd.DataFrame, total_budget: float, bounds: dict[str, tuple[float, float]]) -> pd.DataFrame:
    """Optimize a concave response approximation under explicit channel bounds."""
    table = contributions.set_index("channel").copy(); channels = list(table.index)
    if set(channels) != set(bounds): raise ValueError("Bounds must be supplied for every channel")
    if sum(v[0] for v in bounds.values()) > total_budget or sum(v[1] for v in bounds.values()) < total_budget:
        raise ValueError("Budget is infeasible under the supplied bounds")
    efficiency = table.estimated_roas.clip(lower=0).fillna(0).to_numpy()
    scale = np.maximum(table.spend.to_numpy(), 1)
    def objective(allocation): return -float(np.sum(efficiency * scale * np.log1p(allocation / scale)))
    result = minimize(objective, np.repeat(total_budget / len(channels), len(channels)),
                      bounds=[bounds[c] for c in channels], constraints={"type": "eq", "fun": lambda x: x.sum() - total_budget}, method="SLSQP")
    if not result.success: raise RuntimeError(f"Optimization failed: {result.message}")
    output = pd.DataFrame({"channel": channels, "recommended_budget": result.x,
                           "current_budget": table.spend.to_numpy()})
    output["change"] = output.recommended_budget - output.current_budget
    return output
