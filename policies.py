"""Routing policies (slide 13).

A_baseline    — everyone to Tang (fall back to nearest if Tang ineligible).
B_threshold   — Tang unless Tang queue > τ, then nearest eligible partner.
C_index       — minimize T(z,L) + W_L(λ,t) + 1/μ_L + R(L,k), subject to
                eligibility / hours / supply / urgent-24h cap.
"""
from math import factorial
import config as cfg


# -----------------------------------------------------------------------------
# Queue-wait prediction
# -----------------------------------------------------------------------------
def _erlang_c_wait_min(c, lam, mu):
    """Expected M/M/c wait in queue (minutes). λ, μ per minute."""
    if lam <= 0:
        return 0.0
    rho = lam / (c * mu)
    if rho >= 0.99:
        return 60.0
    a = lam / mu
    sum_terms = sum((a ** n) / factorial(n) for n in range(c))
    last = (a ** c) / factorial(c) / (1 - rho)
    C = last / (sum_terms + last)
    return C / (c * mu - lam)


def predicted_wait(lab_idx, state, t_min):
    """Minutes of expected queue wait at lab_idx.

    Tang: from real-time queue (slide 10 assumption 3).
    Partners: from historical M/M/c with background load only.
    """
    c = cfg.LAB_C[lab_idx]
    mu = cfg.LAB_MU[lab_idx]
    if lab_idx == 0:
        in_sys = state["in_system"][0]
        ahead = max(0, in_sys - c + 1)
        return ahead * (1.0 / mu) / c
    bg = cfg.LAB_BACKGROUND_LAMBDA[lab_idx]
    return _erlang_c_wait_min(c, bg, mu)


# -----------------------------------------------------------------------------
# Eligibility
# -----------------------------------------------------------------------------
def _is_open(lab_idx, t_min):
    o, c = cfg.LAB_HOURS[lab_idx]
    return o <= t_min < c


def eligible_labs(test_idx, t_min, tang_inventory):
    out = []
    for L in range(5):
        if not cfg.ELIGIBLE[test_idx, L]:
            continue
        if not _is_open(L, t_min):
            continue
        if L == 0 and tang_inventory[cfg.TESTS[test_idx]] <= 0:
            continue
        out.append(L)
    return out


# -----------------------------------------------------------------------------
# Policies
# -----------------------------------------------------------------------------
def policy_baseline(zone, test_idx, urgent, t_min, state, tang_inventory):
    elig = eligible_labs(test_idx, t_min, tang_inventory)
    if not elig:
        return None
    if 0 in elig:
        return 0
    return min(elig, key=lambda L: cfg.TRAVEL[zone, L])


def policy_threshold(zone, test_idx, urgent, t_min, state, tang_inventory):
    elig = eligible_labs(test_idx, t_min, tang_inventory)
    if not elig:
        return None
    tang_queue = max(0, state["in_system"][0] - cfg.LAB_C[0])
    if 0 in elig and tang_queue <= cfg.THRESHOLD_TAU:
        return 0
    others = [L for L in elig if L != 0]
    if not others:
        return 0 if 0 in elig else None
    return min(others, key=lambda L: cfg.TRAVEL[zone, L])


def policy_index(zone, test_idx, urgent, t_min, state, tang_inventory):
    elig = eligible_labs(test_idx, t_min, tang_inventory)
    if not elig:
        return None

    def score(L):
        if urgent and cfg.R_DELAY_HOURS[test_idx, L] > cfg.URGENT_TAT_CAP_HOURS:
            return float("inf")
        T = cfg.TRAVEL[zone, L]
        W = predicted_wait(L, state, t_min)
        S = 1.0 / cfg.LAB_MU[L]
        R = cfg.R_DELAY_HOURS[test_idx, L] * 60.0
        return T + W + S + R

    scored = [(L, score(L)) for L in elig]
    feasible = [(L, s) for L, s in scored if s < float("inf")]
    if not feasible:
        # Urgent with no <=24h option: pick fastest result-delay
        return min(elig, key=lambda L: cfg.R_DELAY_HOURS[test_idx, L])
    return min(feasible, key=lambda x: x[1])[0]


POLICIES = {
    "A_baseline":  policy_baseline,
    "B_threshold": policy_threshold,
    "C_index":     policy_index,
}
