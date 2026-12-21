import math
import numpy as np

a_data = np.loadtxt('data/data_09_scripting.csv', delimiter=",", skiprows=1, usecols=(0,1,2)) 
g_data = np.loadtxt('data/data_09_scripting.csv', delimiter = ',', skiprows=1, usecols=(3,4,5))
ts_ms = np.loadtxt('data/data_09_scripting.csv', delimiter = ',', skiprows=1, usecols=(6))
r_m = np.array([0.0292, 0.00495, 0.0074])

X_BIAS = float(-0.26)
Y_BIAS = float(-0.08)
Z_BIAS = float(0.30)
X_SCALE = float(1.01)
Y_SCALE = float(1.01)
Z_SCALE = float(1.00)

K = 432
RAW_A = a_data[K]
RAW_G = g_data[K]


def calibrate(a_k):
    f_cal = a_k
    f_cal[0] = (RAW_A[0] - X_BIAS) / X_SCALE
    f_cal[1] = (RAW_A[1] - Y_BIAS) / Y_SCALE
    f_cal[2] = (RAW_A[2] - Z_BIAS) / Z_SCALE
    return f_cal

def calc_ac(g_k, r_m):
    a_c = np.cross(g_k,np.cross(g_k,r_m))
    return a_c

def calc_alpha(g_k, g_k0, t_k, t_k0):
    dt = (t_k / 1000) - (t_k0 / 1000) #timestamps are in ms, convert to s
    dg_k = g_k - g_k0
    alpha = (1/dt) * dg_k
    return alpha

def calc_at(r_m, g_k, g_k0, t_k, t_k0):
    alpha = calc_alpha(g_k, g_k0, t_k, t_k0)
    at = np.cross(alpha, r_m)
    return at

def calc_uk(uk_0,g_k,t_k,t_k0, f_calk):
    t_k, t_k0 = (t_k / 1000), (t_k0 / 1000)
    mag = np.linalg.norm(f_calk)
    spin = np.linalg.norm(g_k)
    if (9.7 < mag < 9.9) and (spin < 1):
        uk_0 = np.array([0,0,1])
    dt = t_k - t_k0
    uk = uk_0 - np.cross(g_k,uk_0) * (dt / 1000)
    return uk

def calc_ak(f_corr,uk):
    ak = (np.dot(f_corr,uk)) - 9.8
    return ak
    
def calc_v(v_0, ak, dt):
    v = v_0 + (ak * dt)
    return v


dt = (ts_ms[K] / 1000) - (ts_ms[K] / 1000)
f_cal = calibrate(a_data[K])
a_c = calc_ac(g_data[K],r_m)
a_t = calc_at(r_m, g_data[K], g_data[K-1], ts_ms[K], ts_ms[K-1])
f_corr = f_cal - a_c - a_t
uk = calc_uk(np.array([0,0,1]),g_data[K], ts_ms[K], ts_ms[K-1], f_cal)
ak = calc_ak(f_corr, uk)
v = calc_v(0, ak, dt)


print(f'Raw Gyro: {RAW_G}')
print(f'Raw Acc: {RAW_A}')
print(f'f_cal: {f_cal}')
print(f'Ac: {a_c}')
print(f'At: {a_t}')
print(f'f_corr: {f_corr}')
print(f'ak: {ak}')
print(f'Velocity?: {v}')
