"""Shared location of the existing TSMC18 setup. Never write to earlier designs."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
B=HERE.parent/'MZM_Boot'
sys.path.insert(0,str(B))
import local as _base
_base.D=HERE
_base.SNAP=HERE/'Qucs'
from local import *
from dataclasses import dataclass,replace,asdict
from sensor import render
PROJECT=PR.parent/'MZM_ABC_UVLO_prj'
CO=('tt','ss','ff','sf','fs')
TC=(-20,27,70)
def ctrl(stop,step,vec,seed=None):
    return control(stop,step,vec,seed).replace('numdgt=12','numdgt=16')
def u(x):return f'{x:.12g}u'
def pw(pairs):return 'PWL('+' '.join(f'{u(t)} {v:.12g}' for t,v in pairs)+')'
def pool(func,items,n=4):
    with ThreadPoolExecutor(n) as exe:return list(exe.map(func,items))
def dc(cmd,vec,seed=None):
    s='.control\nset wr_singlescale\nset numdgt=16\n'
    if seed:s+=f'setseed {seed}\nreset\n'
    return s+cmd+'\nwrdata wave.dat '+vec+'\nquit\n.endc\n.end\n'

