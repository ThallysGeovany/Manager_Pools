import math

# ----- Parâmetros -----
P_low   = 0.00113212   # BORG por SOL
P_high  = 0.00155905
P_curr  = 0.00128
target_SOL = 2.8792      # você quer manter 5 SOL

# ----- Funções básicas -----
def L_for_target(Pc, Pl, Ph, target_sol):
    term = (1/math.sqrt(Pc) - 1/math.sqrt(Ph)) + (math.sqrt(Pc) - math.sqrt(Pl))/Pc
    return target_sol / term

def amounts(P, Pl, Ph, L):
    # retorna (SOL(P), BORG(P))
    if P <= Pl:
        return (L*(1/math.sqrt(Pl) - 1/math.sqrt(Ph)), 0.0)
    elif P >= Ph:
        return (0.0, L*(math.sqrt(Ph) - math.sqrt(Pl)))
    else:
        return (L*(1/math.sqrt(P) - 1/math.sqrt(Ph)), L*(math.sqrt(P) - math.sqrt(Pl)))

def sol_equiv(P, Pl, Ph, L):
    S, A = amounts(P, Pl, Ph, L)
    return S + A / P

def hedge_SOL(P, Pl, Ph, L, target_sol):
    return target_sol - sol_equiv(P, Pl, Ph, L)

# ----- Cálculos -----
L = L_for_target(P_curr, P_low, P_high, target_SOL)

sol_eq_now   = sol_equiv(P_curr, P_low, P_high, L)
sol_eq_low   = sol_equiv(P_low,  P_low, P_high, L)
sol_eq_high  = sol_equiv(P_high, P_low, P_high, L)

H_now  = hedge_SOL(P_curr, P_low, P_high, L, target_SOL)
H_low  = hedge_SOL(P_low,  P_low, P_high, L, target_SOL)
H_high = hedge_SOL(P_high, P_low, P_high, L, target_SOL)

print(f"L = {L:.9f}")
print(f"SOL_eq(atual)  = {sol_eq_now:.6f} SOL, hedge atual = {H_now:.6f} SOL")
print(f"SOL_eq(inf)    = {sol_eq_low:.6f} SOL, hedge no P_low  = {H_low:.6f} SOL")
print(f"SOL_eq(sup)    = {sol_eq_high:.6f} SOL, hedge no P_high = {H_high:.6f} SOL")