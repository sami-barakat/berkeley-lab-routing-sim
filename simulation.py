"""Discrete-event simulation of one weekday under a chosen routing policy.

Implements slide 11's TAT decomposition:
    TAT = T(z,L) + W_L(λ,t) + 1/μ_L + R(L,k)

Each lab is an M/M/c resource. Partner labs receive background (non-UCB)
Poisson traffic in addition to routed UCB students.
"""
import numpy as np
import simpy

import config as cfg
from policies import POLICIES


# -----------------------------------------------------------------------------
# Background (non-UCB) traffic at partner labs
# -----------------------------------------------------------------------------
def _bg_generator(env, lab_idx, resources, state, rng):
    lam = cfg.LAB_BACKGROUND_LAMBDA[lab_idx]
    if lam <= 0:
        return
    mu = cfg.LAB_MU[lab_idx]
    o, cl = cfg.LAB_HOURS[lab_idx]
    while True:
        yield env.timeout(rng.exponential(1.0 / lam))
        if not (o <= env.now < cl):
            continue
        env.process(_bg_service(env, lab_idx, resources, state, mu, rng))


def _bg_service(env, lab_idx, resources, state, mu, rng):
    state["in_system"][lab_idx] += 1
    with resources[lab_idx].request() as req:
        yield req
        yield env.timeout(rng.exponential(1.0 / mu))
    state["in_system"][lab_idx] -= 1


# -----------------------------------------------------------------------------
# UCB student lifecycle
# -----------------------------------------------------------------------------
def _student(env, zone, test_idx, urgent, lab_idx, resources, state,
             results, t_order, rng):
    travel = float(cfg.TRAVEL[zone, lab_idx])
    yield env.timeout(travel)
    t_arrive = env.now

    state["in_system"][lab_idx] += 1
    with resources[lab_idx].request() as req:
        yield req
        t_start = env.now
        svc = rng.exponential(1.0 / cfg.LAB_MU[lab_idx])
        yield env.timeout(svc)
    state["in_system"][lab_idx] -= 1

    wait = t_start - t_arrive
    result_delay = cfg.R_DELAY_HOURS[test_idx, lab_idx] * 60.0
    tat = travel + wait + svc + result_delay

    results.append({
        "t_order":      t_order,
        "zone":         zone,
        "test":         test_idx,
        "urgent":       urgent,
        "lab":          lab_idx,
        "travel":       travel,
        "wait":         wait,
        "service":      svc,
        "result_delay": result_delay,
        "tat":          tat,
    })


# -----------------------------------------------------------------------------
# Order arrival process (non-homogeneous Poisson via thinning at hour grid)
# -----------------------------------------------------------------------------
def _orders(env, policy_fn, resources, state, results, tang_inventory,
            lost_counter, rng):
    while True:
        rate = cfg.demand_rate(env.now)
        if rate <= 0:
            # Skip to start of next hour
            yield env.timeout(60 - (env.now % 60))
            continue
        yield env.timeout(rng.exponential(1.0 / rate))
        t = env.now
        if cfg.demand_rate(t) <= 0:
            continue

        zone     = int(rng.choice(5, p=cfg.ZONE_WEIGHTS))
        test_idx = int(rng.choice(4, p=cfg.TEST_MIX))
        urgent   = bool(rng.random() < cfg.URGENT_FRAC)

        L = policy_fn(zone, test_idx, urgent, t, state, tang_inventory)
        if L is None:
            lost_counter["lost"] += 1
            continue
        if L == 0:
            tang_inventory[cfg.TESTS[test_idx]] -= 1

        env.process(_student(env, zone, test_idx, urgent, L,
                             resources, state, results, t, rng))


# -----------------------------------------------------------------------------
# Run one day
# -----------------------------------------------------------------------------
def run_day(policy_name, seed):
    rng = np.random.default_rng(seed)
    env = simpy.Environment(initial_time=cfg.DAY_START_MIN)

    resources = [simpy.Resource(env, capacity=cfg.LAB_C[L]) for L in range(5)]
    state = {"in_system": [0] * 5}
    results = []
    lost_counter = {"lost": 0}
    tang_inventory = dict(cfg.TANG_INVENTORY)

    for L in range(1, 5):
        env.process(_bg_generator(env, L, resources, state, rng))
    env.process(_orders(env, POLICIES[policy_name], resources, state,
                        results, tang_inventory, lost_counter, rng))

    env.run(until=cfg.DAY_END_MIN + 5 * 60)
    return results, lost_counter["lost"], tang_inventory
