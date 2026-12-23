# -*- coding: utf-8 -*-
"""E 版用例的判据：两张重读测试图，以及核心电源 RC 图。不调用仿真器。

除 RC 图的读帧核对借用 sim\\MZM_UVLO 的 D 版脚本外，只用 numpy。

输入 d 为 readback_u.parsed() 的第一个返回值：time_s 为时间，v(x) 记为 x，let 向量用原名。
check(名称, d) 返回 (是否通过, 文字说明的各行)。
"""
import numpy as np

TH = 0.9                       # 1.8 V 逻辑的判别电平


def cross(t, y, up=True, th=TH):
    """y 穿过 th 的时刻（线性插值），up 为 True 取上升沿。"""
    s = y > th
    i = np.flatnonzero(s[1:] != s[:-1])
    i = i[s[i + 1] == up]
    return t[i] + (th - y[i]) * (t[i + 1] - t[i]) / (y[i + 1] - y[i])


def at(t, y, x):
    return float(np.interp(x, t, y))


def stay(t, y, lo, hi, limit=1, dur=.005):
    """与 D 版 measure_u.stay 相同：最后一次超出 ±limit 之后的首个点；剩余不足 dur 则视为未锁定。返回 ms。"""
    i = np.flatnonzero((t >= lo) & (t <= hi))
    if not len(i):
        return None
    m = i[abs(y[i]) > limit]
    j = m[-1] + 1 if len(m) else i[0]
    if j > i[-1] or hi - t[j] < dur:
        return None
    return float((t[j] - lo) * 1000)


def codes(d, s):
    """s 时刻的冷/常/热输出码。整机图保存的是 kcold 等 let 向量，读码模块图保存各位。"""
    t = d['time_s']
    if 'kcold' in d:
        return tuple(int(round(at(t, d[k], s))) for k in ('kcold', 'kmid', 'khot'))
    return tuple(int(sum(round(at(t, d[f'{p}{j}'], s) / 1.8) * 2 ** j for j in range(4))) for p in ('cold', 'norm', 'high'))


def frames(d):
    """每次片选：起止时刻、SCK 上升沿数、读完后 1 µs 的校验结果与输出码。"""
    t = d['time_s']
    down = cross(t, d['csb'], False); up = cross(t, d['csb'], True)
    vr = cross(t, d['valid']); fr = cross(t, d['fault']); clk = cross(t, d['sck'])
    out = []
    for a in down:
        later = up[up > a]
        b = later[0] if len(later) else t[-1]
        n = int(np.sum((clk > a) & (clk < b)))
        s = b + 1e-6
        good = [round(at(t, d['good' + c], s) / 1.8) for c in 'cmh']
        ok = bool(np.any((vr > a) & (vr < b + 1e-6)))
        bad = bool(np.any((fr > a) & (fr < b + 1e-6)))
        out.append(dict(start=a, end=b, sck=n, good=good, passed=ok, fault=bad, codes=codes(d, s)))
    return out


def describe(f):
    state = '校验通过' if f['passed'] else ('校验失败，fault' if f['fault'] else '未完成')
    return (f"  片选 {f['start'] * 1e6:10.3f} 至 {f['end'] * 1e6:10.3f} µs    SCK {f['sck']}    "
            f"冷/常/热 {''.join(map(str, f['good']))}    码 {f['codes'][0]}/{f['codes'][1]}/{f['codes'][2]}    {state}")


def retry_info(d, lines):
    """每次 fault 后的 rtry 脉冲、释放时 waitn 电压、到下一次片选的间隔。"""
    t = d['time_s']
    fr = cross(t, d['fault']); rr = cross(t, d['xboot.rtry']); rf = cross(t, d['xboot.rtry'], False)
    pd = cross(t, d['xboot.pgde'], False)
    sel = cross(t, d['csb'], False)
    pg = cross(t, d['pgd']); go = cross(t, d['go'])
    assert len(rr) == len(rf) == len(fr), f'fault 上升 {len(fr)} 次，rtry 上升 {len(rr)} 次、下降 {len(rf)} 次'
    assert len(pd) == len(rr), f'pgde 下降 {len(pd)} 次，与 rtry {len(rr)} 次不符'
    first_wait = (go[0] - pg[0]) * 1e6
    lines.append(f'  上电：pgd 到 go {first_wait:.3f} µs')
    waits = []
    for k, (f, a, b) in enumerate(zip(fr, rr, rf)):
        assert 0 <= a - f < 100e-9 and b > a, (f, a, b)
        width = (b - a) * 1e9
        w = at(t, d['waitn'], b)
        nxt = sel[sel > b]
        gap = (nxt[0] - b) * 1e6 if len(nxt) else None
        assert w < 0.05, f'第 {k + 1} 次释放时 waitn 为 {w:.3f} V，未放完电'
        assert width < 1000, f'第 {k + 1} 次 rtry 持续 {width:.1f} ns'
        if gap is not None:
            waits.append(gap)
        lines.append(f'  第 {k + 1} 次重读：fault {f * 1e6:.4f} µs    rtry 宽 {width:.1f} ns    释放时 waitn {w * 1e3:.2f} mV    '
                     + (f'{gap:.3f} µs 后片选' if gap is not None else '仿真结束前未再片选'))
    for g in waits:
        assert 0.75 * first_wait < g < 1.1 * first_wait, f'重读等待 {g:.1f} µs 与上电等待 {first_wait:.1f} µs 相差过大'
    return fr, rf


def clamp(d, lines):
    """valid 为低时 safe 必须为高（加热钳位）。"""
    t = d['time_s']
    low = (d['valid'] < 0.2) & (d['vdd'] > 1.75)          # 上电爬升段之外
    for x in cross(t, d['valid'], False):
        low &= ~((t >= x) & (t < x + 5e-9))               # 去掉 valid 下降后 5 ns 的门延迟
    assert low.any() and d['safe'][low].min() > 1.6, 'valid 为低时 safe 未保持为高'
    lines.append(f'  valid 为低的 {np.sum(low):,} 个点上 safe 均为高，最低 {d["safe"][low].min():.3f} V')


def bench(d):
    t = d['time_s']
    lines = [f'BootRetryE    {len(t):,} 点    终点 {t[-1] * 1e3:g} ms']
    assert abs(t[-1] - 3.2e-3) < 1e-9
    fs = frames(d)
    lines += [describe(f) for f in fs]
    assert all(f['sck'] == 40 for f in fs), '每帧应有 40 个 SCK'
    first = [f for f in fs if f['start'] < 560e-6]
    mid = [f for f in fs if 560e-6 <= f['start'] < 1400e-6]
    burst = [f for f in fs if 1400e-6 <= f['start'] < 2400e-6]
    after = [f for f in fs if f['start'] >= 2400e-6]
    assert len(first) == 1 and first[0]['fault'] and not first[0]['passed'], '首帧应因 so 被拉低而失败'
    assert len(mid) == 1 and mid[0]['passed'] and not mid[0]['fault'], '首次重读应通过'
    ref = mid[0]['codes']
    assert ref == (3, 3, 4), f'输出码 {ref} 与 D 版镜像 3/3/4 不符'
    assert len(burst) >= 1 and all(f['fault'] and not f['passed'] for f in burst), '1.4 至 2.4 ms 的重读应全部失败'
    assert len(after) >= 1 and after[0]['passed'] and after[0]['codes'] == ref, '2.4 ms 后的重读应通过且码值不变'
    vf = cross(t, d['valid'], False); vf = vf[vf > 1399e-6]
    fl = cross(t, d['flip'], True, 0.5)
    assert len(fl) == 1 and len(vf) and vf[0] - fl[0] < 1e-6
    lines.append(f'  1.4 ms 翻位：flip 过半后 {(vf[0] - fl[0]) * 1e9:.2f} ns valid 撤销')
    retry_info(d, lines)
    clamp(d, lines)
    assert at(t, d['valid'], t[-1]) > 1.5 and at(t, d['safe'], t[-1]) < 0.1
    lines.append(f'  共 {len(fs)} 帧，失败 {sum(f["fault"] for f in fs)} 帧，结束时 valid 为高。')
    return lines


def loop(d):
    t = d['time_s']
    lines = [f'BiasIC_RetryE    {len(t):,} 点    终点 {t[-1] * 1e3:g} ms']
    assert abs(t[-1] - 0.22) < 1e-9
    fs = frames(d)
    lines += [describe(f) for f in fs]
    assert all(f['sck'] == 40 for f in fs), '每帧应有 40 个 SCK'
    assert [f['passed'] for f in fs] == [False, True, True], '应为：首帧失败、重读通过、翻位后重读通过'
    assert fs[1]['codes'] == fs[2]['codes'] == (3, 3, 4)
    fr, rf = retry_info(d, lines)
    assert len(fr) == 2
    vr = cross(t, d['valid'])
    h = d['heatmw']; err = d['errdeg']
    lock1 = stay(t, err, 0, 0.1)
    assert lock1 is not None, '翻位前未锁定'
    lines.append(f'  首次：校验 {vr[0] * 1e6:.3f} µs    锁定 {lock1:.3f} ms（自 0 ms 计）')
    fl = cross(t, d['flip'], True, 0.5)[0]
    vf = cross(t, d['valid'], False); vf = vf[vf > fl - 1e-9][0]
    off = cross(t, h, False, 0.1); off = off[off > fl - 1e-9][0]
    nxt = vr[vr > fl][0]
    hold = (t >= fl + 55e-6) & (t < nxt)
    assert h[hold].max() < 0.01, f'翻位 55 µs 后到重读通过前加热最高 {h[hold].max():.4f} mW'
    lines.append(f'  100 ms 翻位：valid {(vf - fl) * 1e9:.2f} ns 后撤销    加热 {(off - fl) * 1e6:.3f} µs 后降到 0.1 mW 以下')
    relock = stay(t, err, fl, t[-1])
    assert relock is not None, '翻位后到仿真结束未重新锁定'
    lines.append(f'  重读：校验 {(nxt - fl) * 1e6:.3f} µs 后通过    重新锁定 {relock:.3f} ms（自翻位计）')
    late = (t >= t[-1] - .005) & (t <= t[-1] - 1e-8)
    assert np.max(np.abs(err[late])) < 1
    for k, v in (('kact', 4), ('khot', 4), ('kcold', 3), ('kmid', 3)):
        assert np.max(np.abs(d[k][late] - v)) < .02, k
    assert d['safe'][late].max() < .1 and d['valid'][late].min() > 1.5
    lines.append(f'  末 5 ms：相位偏差 {np.mean(err[late]):+.3f}°    加热 {np.mean(h[late]):.3f} mW')
    clamp(d, lines)
    return lines


RC_RAIL, RC_HIGH, RC_TAU = 1.782, 1.89, 22e-6      # 与 make_e.py 中 RC_VDD、RC_R、RC_C 对应
RC_DOWN, RC_SHORT = .110, .135                     # 回落与上游短路的起点


def droop_rc(d):
    """核心电源 RC 图。读帧、数据沿、引脚时序用 D 版 DWide 的同一套脚本；另查回落不误复位、短路时 GO 及时撤销。"""
    from span_verify import FOLDER, probe, check_edges, pin, frames as spi_frames
    name = 'BiasIC_DWideRC'
    t, v, u, go, h, err = (d[k] for k in ('time_s', 'vdd', 'vsup', 'go', 'heatmw', 'errdeg'))
    lines = [f'{name}    {len(t):,} 点    终点 {t[-1] * 1e3:g} ms']
    assert abs(t[-1] - .136) < 1e-9 and np.all(np.diff(t) >= 0) and all(np.isfinite(y).all() for y in d.values()), '数据不完整'

    # 激励与 RC
    for x, want in ((.00022, RC_RAIL), (.097, RC_RAIL), (.0981, RC_HIGH), (.10999, RC_HIGH), (.11000005, (RC_RAIL + RC_HIGH) / 2),
                    (.1100001, RC_RAIL), (.13499, RC_RAIL), (.13500005, RC_RAIL / 2), (.1350002, 0), (.136, 0)):
        assert abs(at(t, u, x) - want) < 2e-5, f'{x * 1e3:g} ms 时 vsup 为 {at(t, u, x):.5f} V，应为 {want:g} V'
    assert np.max(np.abs(d['vh'][t > .00011] - 3.135)) < 1e-6, '加热电源不是 3.135 V'
    drop = at(t, u, .097) - at(t, v, .097)
    assert 0 < drop < 5e-3, f'Rf 上压降 {drop * 1e3:.3f} mV 不合理'
    hi, lo = at(t, v, RC_DOWN - 1e-6), at(t, v, RC_SHORT - 1e-5)
    x = cross(t, v, False, lo + (hi - lo) / np.e)
    tau = x[(x > RC_DOWN) & (x < RC_SHORT)][0] - RC_DOWN - 50e-9
    assert abs(tau / RC_TAU - 1) < .05, f'实测 τ 为 {tau * 1e6:.2f} µs，与设计的 {RC_TAU * 1e6:g} µs 不符'
    lines.append(f'  RC：实测 τ {tau * 1e6:.2f} µs    静态压降 {drop * 1e3:.3f} mV')

    # 短路之前
    cut = t < RC_SHORT
    pre = {k: y[cut] for k, y in d.items()}
    tx = list(spi_frames(pre, RC_RAIL))
    assert len(tx) == 1, f'短路前应只读一次码，实际 {len(tx)} 次'
    a, b, clk, fall, cmd, word = tx[0]
    assert len(clk) == len(fall) == 40 and cmd == 0x300 and word == 0x036324, f'读帧异常：{len(clk)} 个时钟，数据 {word:06X}'
    count = probe(name, 'span', FOLDER, False, data=pre, rail=RC_RAIL)
    edges, bits = check_edges(name, FOLDER, count, 'RC', data=pre, rail=RC_RAIL)
    assert all(q['passed'] for q in count + edges) and len(bits) == 79, '计数器或数据沿核对未通过'
    assert pin(pre, name, 1, *tx[0], rail=RC_RAIL)['passed']
    vr = cross(pre['time_s'], pre['valid'])
    assert len(vr) == 1 and abs(vr[0] - b) < 70e-9 and codes(d, b + 1e-6) == (3, 3, 4), '校验结果或输出码不符'
    assert np.max(pre['fault']) < .1 and np.max(h[t < vr[0] - 1e-9]) < .01, '读码期间出现 fault 或提前加热'
    pg = cross(pre['time_s'], pre['pgd'])
    lines.append(f'  读码：pgd {pg[0] * 1e6:.3f} µs    片选 {a * 1e6:.3f} µs    校验 {vr[0] * 1e6:.3f} µs    时钟 {len(clk)}    数据 {word:06X}')
    for k in ('pgd', 'go', 'valid'):
        assert len(cross(pre['time_s'], pre[k])) == 1 and not len(cross(pre['time_s'], pre[k], False)), f'短路前 {k} 有中断，属于误复位'
    hold = (t >= .097) & cut
    low = {k: np.min(d[k][hold] / v[hold]) for k in ('go', 'valid')}
    assert min(low.values()) > .7, f'回落前后 go、valid 最低为 {low} 倍 VDD'
    lock = stay(t, err, 0, .097)
    assert lock is not None and lock < 92, '首次锁定超时'
    after = (t >= RC_DOWN) & cut
    late = (t >= RC_SHORT - .005) & cut
    peak = np.max(np.abs(err[after]))
    tl, el = t[late], err[late]
    mean = np.sum((el[1:] + el[:-1]) / 2 * np.diff(tl)) / (tl[-1] - tl[0])
    assert peak < 1 and np.max(np.abs(d['kact'][late] - 4)) < .08, f'回落后最大相位偏差 {peak:.3f}°'
    lines.append(f'  锁定 {lock:.3f} ms    回落 108 mV 时 GO 无中断    回落后最大相位偏差 {peak:.3f}°    '
                 f'末段 {mean:+.3f}°')

    # 上游短路
    due = cross(t, v, False, 1.70); due = due[due > RC_SHORT][0]
    off = cross(t, go - .3 * v, False, 0); off = off[off > RC_SHORT][0]
    assert off < due and at(t, go, due) < .51, f'芯片 VDD 降到 1.70 V 时 GO 尚未撤销，晚 {(off - due) * 1e9:.1f} ns'
    cold = cross(t, h, False, .1); cold = cold[cold > RC_SHORT][0]
    assert cold - RC_SHORT < 55e-6 and np.max(h[t > cold + 1e-7]) < .1, '短路后加热未及时关断或重新导通'
    lines.append(f'  上游短路：{(off - RC_SHORT) * 1e9:.1f} ns 后 GO 撤销，比芯片 VDD 降到 1.70 V 早 {(due - off) * 1e9:.1f} ns    '
                 f'加热 {(cold - RC_SHORT) * 1e6:.3f} µs 后降到 0.1 mW')
    return lines


CHECKS = {'BootRetryE': bench, 'BiasIC_RetryE': loop, 'BiasIC_DWideRC': droop_rc}


def check(name, d):
    kind = '核心电源 RC ' if name == 'BiasIC_DWideRC' else '重读'
    try:
        lines = CHECKS[name](d)
        return True, lines + [f'符合 E 版{kind}用例的判据。']
    except (AssertionError, IndexError, KeyError, ValueError) as e:
        return False, [f'{name}：未通过 E 版{kind}用例的检查。', str(e)[:300] or type(e).__name__]
