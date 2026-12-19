import math
import numpy as np
import random
import csv

a_data = np.loadtxt('data/data_08_throw.csv', delimiter=",", skiprows=1, usecols=(0,1,2))
g_data = np.loadtxt('data/data_08_throw.csv', delimiter = ',', skiprows=1, usecols=(0,1,2))      


def calibrate(a_vec):
    ax, ay, az = a_vec
    bx, by, bz = -0.26, -0.08, 0.30
    sx, sy, sz = 1.01, 1.01, 1.00
    f_cal = ()
    f_cal.append((ax - bx) / sx)
    f_cal.append((ay - by) / sy)
    f_cal.append((az - bz) / sz)
    f_cal = np.array(f_cal)
    return f_cal

def a_correction(f_cal, g_vec, delt_g, r_vec, dt):
    g_vec = np.array(g_vec)
    r_vec = np.array(r_vec)
    delt_g = np.array(delt_g)
    centripetal = np.cross(g_vec, (np.cross(g_vec, r_vec)))
    tangential = (1/dt) * delt_g
    f_corr = f_cal - centripetal - tangential
    return f_corr


calibrate(a_data)