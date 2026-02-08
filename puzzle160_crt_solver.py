#!/usr/bin/env python3
"""
Focused solver for Bitcoin Puzzle 160
Based on the pattern: key = 2^159 + offset where offset satisfies remainder conditions
"""

from coincurve import PrivateKey
import gmpy2
from tqdm import tqdm
import itertools

# Target parameters
TARGET_ADDRESS = "1NBC8uXJy1GiJ6drkiZa1WuKn51ps7EPTv"
TARGET_PUBKEY = bytes.fromhex("02e0a8b039282faf6fe0fd769cfbc4b6b4cf8758ba68220eac420e32b91ddfa673")
START_RANGE = 0x8000000000000000000000000000000000000000  # 2^159

# Best remainders from analysis
BEST_REMAINDERS = {71: 41, 67: 51, 59: 25, 47: 37, 29: 23}

def check_key(private_key):
    """Check if a private key matches the target"""
    try:
        privkey = PrivateKey.from_int(int(private_key))
        compressed = privkey.public_key.format(compressed=True)
        return compressed == TARGET_PUBKEY
    except:
        return False

def find_offset_with_remainders():
    """Find offsets that satisfy all remainder conditions"""
    print("Finding offsets that satisfy optimal remainder conditions...")
    
    # We need: (2^159 + offset) % prime = remainder
    # So: offset % prime = (remainder - 2^159 % prime) % prime
    
    required_offset_remainders = {}
    for prime, target_remainder in BEST_REMAINDERS.items():
        start_remainder = START_RANGE % prime
        required_offset_remainder = (target_remainder - start_remainder) % prime
        required_offset_remainders[prime] = required_offset_remainder
        print(f"Offset must satisfy: offset ≡ {required_offset_remainder} (mod {prime})")
    
    # Use CRT to find the base offset
    primes = list(required_offset_remainders.keys())
    remainders = list(required_offset_remainders.values())
    
    base_offset = chinese_remainder_theorem(remainders, primes)
    lcm = 382543669  # Product of all primes
    
    print(f"\nBase offset from CRT: {base_offset}")
    print(f"All valid offsets have form: {base_offset} + k × {lcm}")
    
    return base_offset, lcm

def chinese_remainder_theorem(remainders, moduli):
    """Solve CRT"""
    M = 1
    for m in moduli:
        M *= m
    
    x = 0
    for r, m in zip(remainders, moduli):
        Mi = M // m
        ti = int(gmpy2.invert(Mi, m))
        x += r * Mi * ti
    
    return x % M

def search_offsets(base_offset, lcm, max_k=10000000):
    """Search through valid offsets"""
    print(f"\nSearching offsets up to k = {max_k:,}...")
    
    batch_size = 10000
    found = False
    
    for k_start in tqdm(range(0, max_k, batch_size)):
        candidates = []
        
        for k in range(k_start, min(k_start + batch_size, max_k)):
            offset = base_offset + k * lcm
            candidate = START_RANGE + offset
            
            # Only check if still in valid range
            if candidate > 0xffffffffffffffffffffffffffffffffffffffff:
                break
                
            candidates.append(candidate)
        
        # Batch check
        for candidate in candidates:
            if check_key(candidate):
                print(f"\n🎉 FOUND!")
                print(f"k = {(candidate - START_RANGE - base_offset) // lcm}")
                print(f"Offset = {candidate - START_RANGE}")
                print(f"Private key: {hex(candidate)}")
                verify_key(candidate)
                return candidate
    
    return None

def verify_key(key):
    """Verify the key satisfies all conditions"""
    print("\nVerification:")
    print(f"Key: {hex(key)}")
    
    for prime, expected in BEST_REMAINDERS.items():
        actual = key % prime
        print(f"  {key} ≡ {actual} (mod {prime}) {'✓' if actual == expected else '✗'}")

def explore_nearby_patterns():
    """Explore patterns near the expected solution"""
    print("\nExploring nearby patterns...")
    
    # Get base offset
    base_offset, lcm = find_offset_with_remainders()
    
    # The top candidates from your search had offsets around 2^41 to 2^45
    # Let's focus on that range
    target_offset_magnitude = 2**43  # Middle of the range
    
    k_target = target_offset_magnitude // lcm
    print(f"\nFocusing on k values around {k_target:,}")
    
    # Search around this target
    for k in tqdm(range(max(0, k_target - 1000000), k_target + 1000000)):
        offset = base_offset + k * lcm
        candidate = START_RANGE + offset
        
        if candidate > 0xffffffffffffffffffffffffffffffffffffffff:
            break
            
        if check_key(candidate):
            print(f"\n🎉 FOUND!")
            print(f"k = {k}")
            print(f"Offset = {offset}")
            print(f"Private key: {hex(candidate)}")
            verify_key(candidate)
            return candidate
    
    return None

def main():
    print("Bitcoin Puzzle 160 - Focused Offset Search")
    print("=" * 70)
    print(f"Target: {TARGET_ADDRESS}")
    print(f"Base: 2^159 = {hex(START_RANGE)}")
    print("=" * 70)
    
    # Find the base offset that satisfies all remainder conditions
    base_offset, lcm = find_offset_with_remainders()
    
    print(f"\nKey structure: 2^159 + {base_offset} + k × {lcm}")
    print(f"where k determines which instance we want")
    
    # Based on your top candidates, k should be around 2^43 / lcm ≈ 23,000,000
    estimated_k = 2**43 // lcm
    print(f"\nEstimated k based on top candidates: ~{estimated_k:,}")
    
    # Try nearby patterns first
    result = explore_nearby_patterns()
    
    if not result:
        # Broader search
        print("\nBroadening search...")
        result = search_offsets(base_offset, lcm, max_k=100000000)
    
    if result:
        print(f"\n✅ PUZZLE SOLVED!")
    else:
        print(f"\n❌ Not found in searched range")
        print(f"\nThe key follows the pattern: 2^159 + {base_offset} + k × {lcm}")
        print(f"where k is likely in range 20M - 30M based on your top candidates")

if __name__ == "__main__":
    main()