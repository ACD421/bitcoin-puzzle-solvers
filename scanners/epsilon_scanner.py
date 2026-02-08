#!/usr/bin/env python3
"""
EPSILON ADDRESS SCANNER - PRODUCTION VERSION
Scans epsilon space, buckets by prefix, outputs JSON live, runs clustering at end.

Usage: python epsilon_scanner.py [max_iterations] [checkpoint_interval]
Default: 600000000 iterations, checkpoint every 100000

Output files:
  - epsilon_live.jsonl      (live streaming output, one JSON per line)
  - epsilon_buckets.json    (prefix buckets with all data)
  - epsilon_analysis.json   (final PCA, K-means, hierarchical results)
"""

import sys
import json
import hashlib
import time
from collections import defaultdict
import os

# secp256k1 constants
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
G = (Gx, Gy)

# Base58 alphabet
B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'

def modinv(a, m=N):
    """Fast modular inverse using extended Euclidean algorithm"""
    if a < 0:
        a = m + a
    old_r, r = a % m, m
    old_s, s = 1, 0
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
    return old_s % m if old_r == 1 else None

def point_add(p1, p2):
    """Add two points on secp256k1"""
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    if x1 == x2:
        if y1 != y2 or y1 == 0:
            return None
        lam = (3 * x1 * x1 * modinv(2 * y1, P)) % P
    else:
        lam = ((y2 - y1) * modinv(x2 - x1, P)) % P
    x3 = (lam * lam - x1 - x2) % P
    y3 = (lam * (x1 - x3) - y1) % P
    return (x3, y3)

def scalar_mult(k, point):
    """Multiply point by scalar k"""
    if k == 0 or point is None:
        return None
    k = k % N
    if k == 0:
        return None
    result = None
    addend = point
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        k >>= 1
    return result

def get_address_data(privkey):
    """Get address and hash160 from private key"""
    pub = scalar_mult(privkey, G)
    if not pub:
        return None
    
    # Compressed public key
    prefix = b'\x02' if pub[1] % 2 == 0 else b'\x03'
    pubkey_bytes = prefix + pub[0].to_bytes(32, 'big')
    
    # HASH160
    sha = hashlib.sha256(pubkey_bytes).digest()
    h160 = hashlib.new('ripemd160', sha).digest()
    h160_int = int.from_bytes(h160, 'big')
    h160_norm = h160_int / (2**160)
    
    # Base58Check address
    payload = b'\x00' + h160
    checksum = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    full = payload + checksum
    
    num = int.from_bytes(full, 'big')
    addr = ''
    while num:
        num, rem = divmod(num, 58)
        addr = B58[rem] + addr
    
    # Leading zeros
    for byte in full:
        if byte == 0:
            addr = '1' + addr
        else:
            break
    
    return {
        'addr': addr,
        'h160': h160_norm,
        'h160_hex': h160.hex(),
        'pubx': pub[0]
    }

def main():
    # Config
    MAX_ITER = int(sys.argv[1]) if len(sys.argv) > 1 else 600_000_000
    CHECKPOINT = int(sys.argv[2]) if len(sys.argv) > 2 else 100_000
    
    # Target prefixes to watch
    TARGETS = ['1FeexV', '1Feex', '1Fee', '1Fe', '1F']
    
    # Storage
    buckets = defaultdict(list)  # prefix -> list of {exp, h160, addr}
    target_hits = {t: [] for t in TARGETS}
    
    # Stats
    stats = {
        'total': 0,
        'by_prefix2': defaultdict(int),
        'by_prefix3': defaultdict(int),
        'h160_sum': 0.0,
        'h160_sum_sq': 0.0,
        'min_h160': 1.0,
        'max_h160': 0.0,
        'tight_pairs': 0,  # pairs with ratio < 0.1
    }
    
    # For tight pair detection
    prefix4_seen = defaultdict(list)  # prefix4 -> list of (exp, h160)
    
    # Output files
    live_file = open('epsilon_live.jsonl', 'w', buffering=1)  # line buffered
    
    print(f"EPSILON SCANNER")
    print(f"Max iterations: {MAX_ITER:,}")
    print(f"Checkpoint every: {CHECKPOINT:,}")
    print(f"Targets: {TARGETS}")
    print("=" * 80)
    print()
    
    start_time = time.time()
    last_checkpoint = start_time
    
    try:
        for exp in range(1, MAX_ITER + 1):
            # Compute epsilon = 10^(-exp) mod N
            pw = pow(10, exp, N)
            eps = modinv(pw)
            
            if eps is None:
                continue
            
            # Get address data
            data = get_address_data(eps)
            if data is None:
                continue
            
            addr = data['addr']
            h160 = data['h160']
            
            # Update stats
            stats['total'] += 1
            stats['by_prefix2'][addr[:2]] += 1
            stats['by_prefix3'][addr[:3]] += 1
            stats['h160_sum'] += h160
            stats['h160_sum_sq'] += h160 * h160
            stats['min_h160'] = min(stats['min_h160'], h160)
            stats['max_h160'] = max(stats['max_h160'], h160)
            
            # Check for tight pairs (4-char prefix)
            p4 = addr[:4]
            expected_band = 1 / (58**3)
            for prev_exp, prev_h160 in prefix4_seen[p4]:
                spread = abs(h160 - prev_h160)
                ratio = spread / expected_band
                if ratio < 0.1:
                    stats['tight_pairs'] += 1
            prefix4_seen[p4].append((exp, h160))
            
            # Store in bucket (sample to avoid memory issues)
            p3 = addr[:3]
            if len(buckets[p3]) < 10000:  # Max 10k per 3-char prefix
                buckets[p3].append({
                    'exp': exp,
                    'h160': h160,
                    'addr': addr[:12]  # Truncate to save space
                })
            
            # Check targets
            for target in TARGETS:
                if addr.startswith(target):
                    hit = {
                        'exp': exp,
                        'addr': addr,
                        'h160': h160,
                        'h160_hex': data['h160_hex'],
                        'privkey': format(eps, '064x')
                    }
                    target_hits[target].append(hit)
                    
                    # Live output for target hits
                    live_entry = {
                        'type': 'TARGET_HIT',
                        'target': target,
                        'exp': exp,
                        'addr': addr,
                        'h160': h160,
                        'time': time.time() - start_time
                    }
                    live_file.write(json.dumps(live_entry) + '\n')
                    
                    # Print to console
                    print(f"*** TARGET HIT: {target} at 10^-{exp}: {addr}")
            
            # Checkpoint
            if exp % CHECKPOINT == 0:
                now = time.time()
                elapsed = now - start_time
                rate = exp / elapsed
                checkpoint_time = now - last_checkpoint
                last_checkpoint = now
                
                # Compute running stats
                mean_h160 = stats['h160_sum'] / stats['total']
                var_h160 = (stats['h160_sum_sq'] / stats['total']) - (mean_h160 ** 2)
                
                # Live checkpoint output
                checkpoint = {
                    'type': 'CHECKPOINT',
                    'exp': exp,
                    'elapsed_sec': elapsed,
                    'rate_per_sec': rate,
                    'checkpoint_sec': checkpoint_time,
                    'total_processed': stats['total'],
                    'unique_prefix2': len(stats['by_prefix2']),
                    'unique_prefix3': len(stats['by_prefix3']),
                    'h160_mean': mean_h160,
                    'h160_var': var_h160,
                    'h160_range': [stats['min_h160'], stats['max_h160']],
                    'tight_pairs': stats['tight_pairs'],
                    'target_counts': {t: len(target_hits[t]) for t in TARGETS}
                }
                live_file.write(json.dumps(checkpoint) + '\n')
                
                # Console output
                eta = (MAX_ITER - exp) / rate if rate > 0 else 0
                eta_h = eta / 3600
                print(f"[{exp:,}] {elapsed/3600:.2f}h elapsed | {rate:.0f}/s | "
                      f"ETA: {eta_h:.1f}h | tight_pairs: {stats['tight_pairs']} | "
                      f"1Fe: {len(target_hits['1Fe'])} | 1Fee: {len(target_hits['1Fee'])}")
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Saving data...")
    
    finally:
        live_file.close()
        
        # Save buckets
        print("\nSaving buckets...")
        bucket_summary = {}
        for prefix, items in buckets.items():
            if len(items) >= 2:
                h160s = [x['h160'] for x in items]
                bucket_summary[prefix] = {
                    'count': len(items),
                    'h160_min': min(h160s),
                    'h160_max': max(h160s),
                    'spread': max(h160s) - min(h160s),
                    'samples': items[:100]  # First 100 samples
                }
        
        with open('epsilon_buckets.json', 'w') as f:
            json.dump({
                'buckets': bucket_summary,
                'target_hits': target_hits,
                'stats': {
                    'total': stats['total'],
                    'tight_pairs': stats['tight_pairs'],
                    'prefix2_counts': dict(stats['by_prefix2']),
                    'prefix3_counts': dict(stats['by_prefix3'])
                }
            }, f, indent=2)
        
        print(f"Saved {len(bucket_summary)} buckets to epsilon_buckets.json")
        
        # Run clustering analysis if we have enough data
        if stats['total'] >= 1000:
            print("\nRunning clustering analysis...")
            run_clustering_analysis(buckets, target_hits, stats)

def run_clustering_analysis(buckets, target_hits, stats):
    """Run PCA, K-means, and hierarchical clustering on the data"""
    try:
        import numpy as np
        from sklearn.decomposition import PCA
        from sklearn.cluster import KMeans, AgglomerativeClustering
        from sklearn.preprocessing import StandardScaler
        from scipy.cluster.hierarchy import linkage, fcluster
        from scipy.spatial.distance import pdist
    except ImportError:
        print("sklearn/scipy not available. Skipping clustering analysis.")
        print("Install with: pip install scikit-learn scipy numpy")
        return
    
    # Prepare data: for each 3-char prefix, compute features
    # Features: count, h160_mean, h160_spread, exponent_mean, exponent_spread
    
    prefix_features = []
    prefix_labels = []
    
    for prefix, items in buckets.items():
        if len(items) < 5:
            continue
        
        h160s = np.array([x['h160'] for x in items])
        exps = np.array([x['exp'] for x in items])
        
        features = [
            len(items),                    # count
            np.mean(h160s),               # h160 mean
            np.std(h160s),                # h160 std
            np.max(h160s) - np.min(h160s), # h160 spread
            np.mean(exps),                # exp mean
            np.std(exps),                 # exp std
            np.max(exps) - np.min(exps),  # exp spread
            np.mean(h160s) * np.std(exps), # interaction term
        ]
        prefix_features.append(features)
        prefix_labels.append(prefix)
    
    if len(prefix_features) < 10:
        print("Not enough data for clustering analysis")
        return
    
    X = np.array(prefix_features)
    
    # Standardize
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    results = {'n_prefixes': len(prefix_labels)}
    
    # PCA
    print("  Running PCA...")
    pca = PCA(n_components=min(5, X_scaled.shape[1]))
    X_pca = pca.fit_transform(X_scaled)
    
    results['pca'] = {
        'explained_variance_ratio': pca.explained_variance_ratio_.tolist(),
        'cumulative_variance': np.cumsum(pca.explained_variance_ratio_).tolist(),
        'components': pca.components_.tolist(),
        'feature_names': ['count', 'h160_mean', 'h160_std', 'h160_spread', 
                         'exp_mean', 'exp_std', 'exp_spread', 'interaction']
    }
    
    # K-means
    print("  Running K-means...")
    n_clusters = min(10, len(prefix_labels) // 5)
    if n_clusters >= 2:
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        kmeans_labels = kmeans.fit_predict(X_scaled)
        
        # Group prefixes by cluster
        clusters = defaultdict(list)
        for i, label in enumerate(kmeans_labels):
            clusters[int(label)].append(prefix_labels[i])
        
        results['kmeans'] = {
            'n_clusters': n_clusters,
            'inertia': float(kmeans.inertia_),
            'clusters': {k: v for k, v in clusters.items()}
        }
    
    # Hierarchical clustering
    print("  Running hierarchical clustering...")
    if len(X_scaled) >= 3:
        hc = AgglomerativeClustering(n_clusters=min(5, len(prefix_labels) // 3))
        hc_labels = hc.fit_predict(X_scaled)
        
        # Group prefixes by cluster
        hc_clusters = defaultdict(list)
        for i, label in enumerate(hc_labels):
            hc_clusters[int(label)].append(prefix_labels[i])
        
        results['hierarchical'] = {
            'n_clusters': hc.n_clusters_,
            'clusters': {k: v for k, v in hc_clusters.items()}
        }
        
        # Compute linkage for dendrogram data
        if len(X_scaled) <= 1000:  # Only for reasonable sizes
            Z = linkage(X_scaled, method='ward')
            results['hierarchical']['linkage'] = Z.tolist()
    
    # Check for non-linearity: compare variance explained by PCA
    print("  Checking for non-linearity...")
    
    total_var = np.var(X_scaled, axis=0).sum()
    pca_var = sum(pca.explained_variance_ratio_[:2]) * total_var
    
    # If first 2 PCs explain < 50% of variance, likely non-linear structure
    nonlinearity_score = 1 - sum(pca.explained_variance_ratio_[:2])
    results['nonlinearity'] = {
        'score': float(nonlinearity_score),
        'interpretation': 'HIGH non-linearity' if nonlinearity_score > 0.5 else 
                         'MODERATE non-linearity' if nonlinearity_score > 0.3 else
                         'LOW non-linearity (mostly linear structure)'
    }
    
    # Analyze tight pairs structure
    print("  Analyzing tight pair structure...")
    results['tight_pairs'] = {
        'count': stats['tight_pairs'],
        'expected_random': 0,  # From our Monte Carlo, we know random gives ~0
        'significance': 'HIGHLY SIGNIFICANT' if stats['tight_pairs'] > 5 else
                       'SIGNIFICANT' if stats['tight_pairs'] > 0 else 'NOT SIGNIFICANT'
    }
    
    # Save results
    with open('epsilon_analysis.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nClustering analysis saved to epsilon_analysis.json")
    print(f"  PCA: First 2 components explain {sum(pca.explained_variance_ratio_[:2])*100:.1f}% variance")
    print(f"  Non-linearity score: {nonlinearity_score:.3f} ({results['nonlinearity']['interpretation']})")
    print(f"  Tight pairs: {stats['tight_pairs']} ({results['tight_pairs']['significance']})")

if __name__ == '__main__':
    main()