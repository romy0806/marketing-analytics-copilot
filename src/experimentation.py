from __future__ import annotations

import math
from statistics import NormalDist


def proportion_test(control_users: int, control_conversions: int, variant_users: int, variant_conversions: int) -> dict:
    if min(control_users, variant_users) <= 0: raise ValueError("Group sizes must be positive")
    if not 0 <= control_conversions <= control_users or not 0 <= variant_conversions <= variant_users:
        raise ValueError("Conversions must be between zero and group size")
    control = control_conversions / control_users; variant = variant_conversions / variant_users
    pooled = (control_conversions + variant_conversions) / (control_users + variant_users)
    se = math.sqrt(pooled * (1 - pooled) * (1 / control_users + 1 / variant_users))
    z = (variant - control) / se if se else 0; p = 2 * (1 - NormalDist().cdf(abs(z)))
    diff_se = math.sqrt(control * (1 - control) / control_users + variant * (1 - variant) / variant_users)
    return {"control_rate": control, "variant_rate": variant, "absolute_lift": variant - control,
            "relative_lift": (variant - control) / control if control else 0, "p_value": p,
            "ci_lower": variant - control - 1.96 * diff_se, "ci_upper": variant - control + 1.96 * diff_se,
            "significant": p < .05}
