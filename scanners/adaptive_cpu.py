#!/usr/bin/env python3
"""
PURE PYTHON ADAPTIVE SCANNER
No CUDA required - uses multiprocessing for parallelism

While you compile the CUDA version, this will get started immediately.

Run: python adaptive_cpu.py --start 40000000 --end 220000000 --workers 16

Based on Andrew's 38 1Feex hits, focuses on UNCOMPRESSED addresses only.
"""

import hashlib
import time
from multiprocessing import Pool, cpu_count
from gmpy2 import mpz, invert, powmod
from collections import defaultdict

# Constants
P = mpz(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F)
N = mpz(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141)
Gx = mpz(0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798)
Gy = mpz(0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
INV10 = mpz(pow(10, int(N) - 2, int(N)))

TARGET = "1FeexV6bAHb8ybZjqQMjJrcCrHGW9sb6uF"
TARGET_H160 = bytes.fromhex("a0b0d60e5991578ed37cbda2b17d8b2ce23ab295")
B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'

# Build G table on module load
print("Building G table...", end=' ', flush=True)
G_TABLE = []
px, py = Gx, Gy
for i in range(256):
    G_TABLE.append((int(px), int(py)))
    s = (3 * px * px * invert(2 * py, P)) % P
    px, py = (s * s - 2 * px) % P, (s * (px - (s * s - 2 * px) % P) - py) % P
print("done")

def modinv_p(a):
    return pow(a, P - 2, P)

def ec_add(p1, p2):
    if p1 is None: return p2
    if p2 is None: return p1
    x1, y1 = p1
    x2, y2 = p2
    P_int = int(P)
    if x1 == x2:
        if y1 != y2: return None
        s = (3 * x1 * x1 * pow(2 * y1, P_int - 2, P_int)) % P_int
    else:
        s = ((y2 - y1) * pow(x2 - x1, P_int - 2, P_int)) % P_int
    x3 = (s * s - x1 - x2) % P_int
    y3 = (s * (x1 - x3) - y1) % P_int
    return (x3, y3)

def scalar_mult(k):
    k = int(k) % int(N)
    if k == 0: return None
    result = None
    for i in range(256):
        if k & 1:
            result = ec_add(result, G_TABLE[i])
        k >>= 1
        if k == 0: break
    return result

def to_h160_uncompressed(point):
    if point is None: return None
    px, py = point
    pub = b'\x04' + px.to_bytes(32, 'big') + py.to_bytes(32, 'big')
    return hashlib.new('ripemd160', hashlib.sha256(pub).digest()).digest()

def h160_to_addr(h160):
    d = b'\x00' + h160
    c = hashlib.sha256(hashlib.sha256(d).digest()).digest()[:4]
    n = int.from_bytes(d + c, 'big')
    out = []
    while n:
        n, r = divmod(n, 58)
        out.append(B58[r])
    for b in d:
        if b == 0: out.append('1')
        else: break
    return ''.join(reversed(out))

def prefix_match(addr):
    if not addr: return 0
    for i in range(min(len(addr), len(TARGET))):
        if addr[i] != TARGET[i]: return i
    return min(len(addr), len(TARGET))

# Worker function
def worker(args):
    start_exp, count, step = args
    eps = mpz(powmod(INV10, start_exp, N))
    eps_step = mpz(powmod(INV10, step, N))
    
    results = []
    for i in range(count):
        exp = start_exp + i * step
        point = scalar_mult(int(eps))
        h160 = to_h160_uncompressed(point)
        
        if h160 and h160[:2] == TARGET_H160[:2]:  # Fast filter: first 2 bytes
            addr = h160_to_addr(h160)
            match = prefix_match(addr)
            if match >= 5:  # 1Feex+
                results.append((exp, addr, match))
        
        eps = (eps * eps_step) % N
    
    return results

def scan(start, end, workers=16, batch=2000, step=1):
    print(f"\n{'='*70}")
    print(f"ADAPTIVE CPU SCANNER (Pure Python)")
    print(f"{'='*70}")
    print(f"Target: {TARGET}")
    print(f"Range:  10^-{start:,} to 10^-{end:,}")
    print(f"Step:   {step}")
    print(f"Workers: {workers}")
    print()
    
    t0 = time.time()
    lt = t0
    current = start
    total_checked = 0
    
    stats = {'feex': 0, 'feexv': 0, 'feexv6': 0}
    all_hits = []
    
    log = open(f"adaptive_scan_{start}_{end}.log", "a")
    
    try:
        with Pool(workers) as pool:
            while current < end:
                # Build jobs
                jobs = []
                for _ in range(workers * 2):
                    if current >= end: break
                    n = min(batch, (end - current) // step)
                    if n <= 0: break
                    jobs.append((current, n, step))
                    current += n * step
                
                if not jobs: break
                
                # Execute
                for results in pool.map(worker, jobs):
                    for exp, addr, match in results:
                        all_hits.append((exp, addr, match))
                        
                        if match >= 5: stats['feex'] += 1
                        if match >= 6:
                            stats['feexv'] += 1
                            msg = f"*** 1FeexV: 10^-{exp}: {addr}"
                            print(msg)
                            log.write(msg + "\n")
                        if match >= 7:
                            stats['feexv6'] += 1
                            msg = f"\n!!! 1FeexV6+: 10^-{exp}: {addr}"
                            print(msg)
                            log.write(msg + "\n")
                            
                            if addr == TARGET:
                                msg = f"\n{'!'*60}\nTARGET FOUND: 10^-{exp}\n{'!'*60}"
                                print(msg)
                                log.write(msg + "\n")
                        
                        log.flush()
                
                total_checked += sum(j[1] for j in jobs)
                
                # Progress
                now = time.time()
                if now - lt >= 5:
                    rate = total_checked / (now - t0)
                    eta = (end - current) / step / rate if rate > 0 else 0
                    pct = 100 * (current - start) / (end - start)
                    print(f"[{pct:5.1f}%] {current:,} | {rate:,.0f}/s | "
                          f"1Feex:{stats['feex']} 1FeexV:{stats['feexv']} | ETA {eta/3600:.1f}h")
                    lt = now
    
    except KeyboardInterrupt:
        print("\n\nStopped.")
    finally:
        log.close()
    
    elapsed = time.time() - t0
    print(f"\n{'='*70}")
    print(f"COMPLETE: {total_checked:,} in {elapsed:.0f}s = {total_checked/elapsed:,.0f}/s")
    print(f"1Feex:{stats['feex']} | 1FeexV:{stats['feexv']} | 1FeexV6:{stats['feexv6']}")
    print()
    
    # Show hits
    if all_hits:
        print("ALL HITS:")
        for exp, addr, match in sorted(all_hits, key=lambda x: x[0]):
            marker = " ← TARGET!" if addr == TARGET else ""
            v = "*" * (match - 4)
            print(f"  {v} 10^-{exp:,}: {addr} [{match}]{marker}")
    
    return all_hits

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--start', type=int, default=40_000_000)
    p.add_argument('--end', type=int, default=220_000_000)
    p.add_argument('--step', type=int, default=1, help='Sparse=10, Normal=1')
    p.add_argument('--workers', type=int, default=16)
    p.add_argument('--batch', type=int, default=2000)
    args = p.parse_args()
    
    scan(args.start, args.end, args.workers, args.batch, args.step)
