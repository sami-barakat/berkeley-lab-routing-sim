"""System parameters for the UHS lab routing simulation.

All times in minutes unless stated. Day = single weekday.
Numbers are reasonable defaults consistent with the slide deck;
tune freely.
"""
import numpy as np

# -----------------------------------------------------------------------------
# Zones (slide 6)
# -----------------------------------------------------------------------------
ZONES = ["Southside", "Northside", "Downtown", "Elmwood", "NorthBerkeley"]
ZONE_WEIGHTS = np.array([0.35, 0.25, 0.15, 0.15, 0.10])

# -----------------------------------------------------------------------------
# Labs L0..L4 (slide 5)
# -----------------------------------------------------------------------------
LABS = ["Tang", "Quest", "Sutter", "OM_Univ", "OM_Shtk"]

# Travel time T(z, L) — rows = zone, cols = lab (slide 6 matrix)
TRAVEL = np.array([
    [ 3, 20, 16, 11, 15],   # Southside
    [17, 35, 29,  7, 17],   # Northside
    [ 8, 30,  5,  8, 15],   # Downtown
    [23,  8, 25, 32, 36],   # Elmwood
    [43, 65, 58, 35, 27],   # North Berkeley
])

# Phlebotomist capacity c_L
LAB_C = [3, 4, 4, 2, 2]

# Service rate μ_L per phlebotomist (per minute). Mean 12 min ⇒ 1/12.
LAB_MU = [1/12.0] * 5

# Operating hours (open_min, close_min) — single weekday
LAB_HOURS = [
    ( 9*60,   17*60),    # Tang   9–5
    ( 7*60,   16.5*60),  # Quest  7–4:30
    ( 7*60,   17.5*60),  # Sutter 7–5:30
    ( 8*60,   20.5*60),  # OM Univ 8–8:30
    ( 8*60,   16.5*60),  # OM Shtk 8–4:30
]

# Background (non-UCB) Poisson rate per lab, per minute.
# Set so partner labs run at ~50% utilization from external traffic alone.
LAB_BACKGROUND_LAMBDA = [
    0.0,                       # Tang — UCB-only
    0.50 * 4 * (1/12.0),       # Quest
    0.50 * 4 * (1/12.0),       # Sutter
    0.50 * 2 * (1/12.0),       # OM Univ
    0.50 * 2 * (1/12.0),       # OM Shtk
]

# -----------------------------------------------------------------------------
# Test types (slide 7)
# -----------------------------------------------------------------------------
TESTS = ["rapid", "standard", "microbio", "endocrine"]
TEST_MIX = np.array([0.40, 0.35, 0.15, 0.10])

# Eligibility: ELIGIBLE[k, L] = 1 if lab L can run test type k
ELIGIBLE = np.array([
    # Tang Quest Sutter OM_U OM_S
    [1,    1,    1,     1,   1],   # rapid
    [1,    1,    1,     1,   1],   # standard
    [1,    1,    1,     0,   0],   # microbio (OM doesn't run cultures)
    [1,    1,    1,     0,   0],   # endocrine (OM doesn't run endocrine)
])

# Result delay R(L, k) in HOURS. Rows = test, cols = lab.
# Specialty advantages: Quest fast for microbio, Sutter fast for endocrine.
# OM clinics send out anything beyond rapid/standard ⇒ effectively infeasible.
R_DELAY_HOURS = np.array([
    # Tang  Quest  Sutter  OM_U   OM_S
    [  1,    24,    24,     4,     4 ],   # rapid       (in-house ~1h at Tang)
    [ 24,    24,    24,    36,    36 ],   # standard    (send-out next-day)
    [ 72,    36,    48,   999,   999 ],   # microbio    (Quest specialty)
    [ 48,    48,    24,   999,   999 ],   # endocrine   (Sutter specialty)
])

# -----------------------------------------------------------------------------
# Demand λ(t) — orders / minute, by hour of day (slide 7: 9–11, 13–15 peaks)
# Roughly 90k/yr ÷ 250 weekdays ≈ 360/day; we set ~330/day.
# -----------------------------------------------------------------------------
HOURLY_DEMAND = {
     9: 60, 10: 55, 11: 30, 12: 20,
    13: 55, 14: 50, 15: 35, 16: 25,
}

def demand_rate(t_min):
    """Per-minute order arrival rate at simulation time t_min."""
    h = int(t_min // 60)
    return HOURLY_DEMAND.get(h, 0) / 60.0

# -----------------------------------------------------------------------------
# Tang daily inventory per test type (slide 9, assumption 4)
# -----------------------------------------------------------------------------
TANG_INVENTORY = {
    "rapid":     60,
    "standard":  80,
    "microbio":  25,
    "endocrine": 20,
}

# -----------------------------------------------------------------------------
# Urgent / routine (slide 7, assumption 3)
# -----------------------------------------------------------------------------
URGENT_FRAC = 0.30
URGENT_TAT_CAP_HOURS = 24

# -----------------------------------------------------------------------------
# Policy parameters
# -----------------------------------------------------------------------------
THRESHOLD_TAU = 4   # Policy B: spill when Tang queue length > τ

# -----------------------------------------------------------------------------
# Simulation horizon
# -----------------------------------------------------------------------------
DAY_START_MIN = 7  * 60
DAY_END_MIN   = 21 * 60
N_DAYS_DEFAULT = 200
RNG_SEED = 42
