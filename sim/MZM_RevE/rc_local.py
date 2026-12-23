# -*- coding: utf-8 -*-
"""核心电源加 RC 滤波的本机验证：只供 Claude 在 Linux 上预研，不改正式图，也不写归档。

测试电路取自归档的扫描网表（监测器 + 计时器 + 180 fF 的 GO 负载），原样读入后只做两处改动：
  E   在 pgd 与计时器之间插入 IcRetryE（fault 接地；新增管子用不带失配的模型，不影响原有失配抽样）；
  RC  把理想源移到 vsup，经 Rf 接到芯片侧 vdd，vdd 对地接 Cf，并加 22.5 kΩ 模拟整机约 80 µA 的其余耗电。
三组激励：
  multi  15 个角点，VH 3.30 V：108 mV 回落（100、200 ns）、1.71 V 真欠压、从 1.80 V 用 5 µs 掉电；
  mc     3 组温度/工艺角 × 13 个样本（种子 0 为该组的无失配对照），VH 3.135 V：36 mV 与 108 mV 回落、真欠压、掉电；
  end    15 个角点 + 12 个失配样本，VH 3.135 V：从 1.782 V 用 5 µs 掉电；RC 版另测上游 100 ns 内短路到零。

用法：python3 rc_local.py 组名 版本[,版本...] [--only 角点,温度,种子] [--jobs 4]
版本写法：D、E、E_rc4.7x4.7（欧姆 x 微法）、E_rc4.7x4.7_short（仅 end 组）。
"""
import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from ng47_local import ALERT, MODELS, NG, RUNS

ARC = Path('/c/Users/__WINUSER__/Desktop/Projects/资料整理/03 设计与仿真/MZM_UVLO')
OUT = RUNS / 'rc'
# ngspice 的 setseed 用系统 rand() 播种，Windows 与 Linux 不同；垫片换成 Windows 的算法，失配样本才与归档相同。
MSRAND = Path.home() / 'opt/msrand/msrand.so'

RETRY = """.subckt EInv vp a y
Mgp y a vp vp pch W=2U L=0.36U
Mgn y a 0 0 nch W=1U L=0.36U
.ends EInv
.subckt EInv4 vp a y
Mgp y a vp vp pch W=8U L=0.36U
Mgn y a 0 0 nch W=4U L=0.36U
.ends EInv4
.subckt ENd2 vp a b y
Mgp0 y a vp vp pch W=2U L=0.36U
Mgp1 y b vp vp pch W=2U L=0.36U
Mgn0 y a jg1 0 nch W=2U L=0.36U
Mgn1 jg1 b 0 0 nch W=2U L=0.36U
.ends ENd2
.subckt IcRetryE vp pgd fault waitn go pgde rtry
MDp disc go vp vp pch W=0.4U L=4U
MDn disc waitn 0 0 nch W=0.4U L=0.36U
MCdl 0 disc 0 0 nch W=6U L=6U
Xchg vp disc chg EInv
Xfb vp fault fb EInv
Xn1 vp chg rtry n1 ENd2
Xq vp fb n1 rtry ENd2
Xrb vp rtry rb EInv
Xpa vp pgd rb pgn ENd2
Xpe vp pgn pgde EInv4
.ends IcRetryE
"""


def table(name):
    return list(csv.DictReader(open(ARC / 'results' / name, encoding='utf-8-sig')))


def cases(kind):
    """返回 (co, 温度, 种子, 归档网表路径, 归档读数行)。"""
    if kind == 'multi':
        rows, folder = table('rail_size_D.csv'), 'rail_size'
    elif kind == 'mc':
        rows = [r for g in ('ss27', 'ss70', 'ffn') for r in table(f'size_mc_{g}.csv') if r['label'] == 'base']
        folder = 'size_mc'
    else:
        rows = [r for g in ('lp', 'lm') for r in table(f'endpoint_{g}.csv') if float(r['fall_us']) == 5]
        folder = 'drop_endpoints'
    out = []
    for r in rows:
        p = ARC / 'diagnostics' / folder / (r['deck'][:16] + '.cir')
        assert hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest() == r['deck'], ('归档网表与散列不符', p)
        out.append((r['co'], int(r['temp_C']), int(r.get('seed') or 0), p, r))
    return out


def swap(s, old, new):
    assert s.count(old) == 1, ('应恰好出现一次', old, s.count(old))
    return s.replace(old, new)


def build(src, variant):
    s, cols = src, ''
    if variant.startswith('E'):
        s = swap(s, '\nXStart vdd pgd waitn go IcWait\n',
                 '\n' + RETRY + 'XStart vdd pgde waitn go IcWait\nXRetry vdd pgd 0 waitn go pgde rtry IcRetryE\n')
        cols += ' v(pgde) v(rtry)'
    m = re.search(r'_rc([\d.]+)x([\d.]+)', variant)
    if m:
        s = swap(s, '\nVdd vdd 0 PWL(', '\nVdd vsup 0 PWL(')
        s = swap(s, '\nVhh vh 0 PWL(', f'\nRfilt vsup vdd {m[1]}\nCfilt vdd 0 {m[2]}u\nRrest vdd 0 22.5k\nVhh vh 0 PWL(')
        cols += ' v(vsup)'
    if variant.endswith('_short'):
        s = swap(s, ' 1205u 0)\n', ' 1200.1u 0)\n')
    w = re.search(r'(?m)^wrdata wave\.dat (.*)$', s)
    names = [n[2:-1] if n[0] == 'v' else n for n in re.findall(r'[vi]\([^)]+\)', w[1] + cols)]   # 电流保留 i(…) 全名
    return swap(s, w[0], w[0] + cols), names


def solve(deck, names):
    mc = 'setseed' in deck
    wd = OUT / (hashlib.sha256(deck.encode()).hexdigest()[:16] + ('_win' if mc else ''))
    env = dict(os.environ, LD_PRELOAD=str(MSRAND)) if mc else None
    npz = wd / 'wave.npz'
    if not npz.exists():
        wd.mkdir(parents=True, exist_ok=True)
        (wd / '.spiceinit').write_text(f'set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . {MODELS} )\n')
        (wd / 'run.cir').write_text(deck)
        p = subprocess.run([str(NG), '-b', 'run.cir'], cwd=wd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
        log = re.sub(r'\s*Reference value\s*:\s*\S+', '', p.stdout.decode('utf8', 'replace'))
        (wd / 'ngspice.log').write_text(log)
        bad = [l for l in log.splitlines() if re.search(ALERT, l, re.I)]
        if bad or not (wd / 'wave.dat').exists():
            raise RuntimeError(f'{wd.name}: ' + ' | '.join(bad[:2] or ['没有输出']))
        np.savez_compressed(npz, a=np.loadtxt(wd / 'wave.dat', skiprows=int(not (wd / 'wave.dat').open().readline().split()[0][:1].isdigit())))
        (wd / 'wave.dat').unlink()
    a = np.load(npz)['a']
    assert a.shape[1] == len(names) + 1 and np.isfinite(a).all(), (a.shape, names)
    return a[:, 0] * 1e6, dict(zip(names, a[:, 1:].T)), wd.name


def edges(x, y, up):
    i = np.flatnonzero((y[:-1] < 0) & (y[1:] >= 0) if up else (y[:-1] >= 0) & (y[1:] < 0))
    return x[i] - y[i] * (x[i + 1] - x[i]) / (y[i + 1] - y[i])


# 各激励的时间窗，单位 µs：放行截止、要求保持的窗口、真欠压 [起, 应已复位, 开始恢复, 恢复后截止]、掉电起点
PLAN = {'multi': dict(on=1200, hold=[('108mV_100ns', 1200, 2100), ('回升', 2100, 3000), ('108mV_200ns', 3000, 4200)],
                      uv=(4200, 4345, 4350, 5400), off=5400),
        'mc': dict(on=1050, hold=[('36mV_100ns', 1050, 2650), ('108mV_100ns', 2650, 4450)],
                   uv=(4450, 4595, 4600, 5600), off=6150),
        'end': dict(on=1200, hold=[], uv=None, off=1200)}


def assess(kind, x, d):
    p, v, g = PLAN[kind], d['vdd'], d['go']
    y = g - .5 * v
    up, dn = edges(x, y, True), edges(x, y, False)
    r = dict(boot_us=float(up[(up > 40) & (up < p['on'])][-1] - 100) if ((up > 40) & (up < p['on'])).any() else None)
    r['boot'] = r['boot_us'] is not None and bool(np.interp(p['on'] - 1, x, y) > 0)
    for name, a, b in p['hold']:
        n = int(((dn >= a) & (dn < b)).sum())
        m = (x >= a) & (x < b)
        r[name] = n == 0 and bool((g[m] > .9 * v[m]).all())
        r[name + '_diff_mV'] = float(((d['xguard.tc'] - d['xguard.ea'])[m]).min() * 1e3)
    if p['uv']:
        a, b, c, e = p['uv']
        q = dn[(dn >= a) & (dn < c)]
        r['uv'] = len(q) == 1 and bool(np.interp(b, x, g) < .1)
        r['trip_V'] = float(np.interp(q[0], x, v)) if len(q) else None
        q = up[(up >= c) & (up < e)]
        r['rearm'] = len(q) == 1 and bool(np.interp(e - 1, x, y) > 0)
        r['rearm_us'] = float(q[0] - c) if len(q) else None
    m = x >= p['off']
    due = edges(x[m], v[m] - 1.70, False)
    q = edges(x[m], g[m] - .3 * v[m], False)
    r['due_ns'] = float((due[0] - p['off']) * 1e3)
    r['margin_ns'] = float((due[0] - q[0]) * 1e3) if len(q) else None
    r['timely'] = bool(len(q) and q[0] < due[0] and np.interp(due[0], x, g) < .51)
    return r


def one(kind, case, variant):
    co, t, seed, path, ref = case
    t0 = time.time()
    try:
        deck, names = build(path.read_text(), variant)
        x, d, key = solve(deck, names)
        r = assess(kind, x, d)
        r['error'] = ''
    except (RuntimeError, subprocess.TimeoutExpired) as e:
        r, key = dict(error=str(e)[:200]), ''
    r.update(kind=kind, variant=variant, co=co, temp_C=t, seed=seed, archive_margin_ns=float(ref['margin_ns']),
             run=key, seconds=round(time.time() - t0, 1))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kind', choices=PLAN)
    ap.add_argument('variants')
    ap.add_argument('--only', action='append', default=[])
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    todo = [(a.kind, c, v) for v in a.variants.split(',') for c in cases(a.kind)
            if not a.only or f'{c[0]},{c[1]},{c[2]}' in a.only]
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(a.jobs) as pool, open(OUT / 'results.jsonl', 'a', encoding='utf-8') as f:
        for r in pool.map(lambda q: one(*q), todo):
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
            f.flush()
            hold = ' '.join(f"{k}={'保持' if r[k] else '误复位'}" for k in ('36mV_100ns', '108mV_100ns', '108mV_200ns') if k in r)
            print(r['variant'], r['co'], r['temp_C'], r['seed'], r['error'] or
                  f"{hold} 欠压={r.get('uv')} 恢复={r.get('rearm')} 提前量={r['margin_ns']:.2f} ns（归档 D {r['archive_margin_ns']:.2f}）",
                  f"{r['seconds']} s", flush=True)


if __name__ == '__main__':
    main()
