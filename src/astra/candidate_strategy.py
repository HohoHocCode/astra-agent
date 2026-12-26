"""Only the experimental worker imports this policy. Inputs are two booleans."""
from .protocol import require


def keep_original(policy, direct, hinted):
    require(type(direct) is bool and type(hinted) is bool, "invalid_route_signal")
    if policy == "NO_OP":
        return False
    if policy == "CONTROLLED_REGRESSION":
        return True
    require(policy == "ROUTE_CONSISTENCY_V1", "unknown_candidate")
    return direct and not hinted
