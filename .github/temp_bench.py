import time, sys
import numpy as np, ducc0
lmax, spin = 2000, 2
rng = np.random.default_rng(0)
n = (lmax + 1) * (lmax + 2) // 2
alm = rng.standard_normal((2, n)) + 1j * rng.standard_normal((2, n))
kw = dict(spin=spin, lmax=lmax, geometry="GL")
f=getattr(ducc0.misc,'psabi_level',None)
print(ducc0.__version__, "psabi", f() if f else ducc0.misc.cpu_info())
for nthreads in (1, 4):
    ts, ta = [], []
    for _ in range(4):
        t0 = time.perf_counter()
        m = ducc0.sht.synthesis_2d(alm=alm, ntheta=lmax + 1, nphi=2 * lmax + 2, nthreads=nthreads, **kw)
        t1 = time.perf_counter()
        ducc0.sht.adjoint_synthesis_2d(map=m, nthreads=nthreads, **kw)
        ts.append(t1 - t0); ta.append(time.perf_counter() - t1)
    print(f"{nthreads} threads: synthesis {min(ts):.2f} s, adjoint {min(ta):.2f} s", flush=True)
