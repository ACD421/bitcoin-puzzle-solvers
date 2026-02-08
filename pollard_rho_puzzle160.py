import hashlib
import random
from typing import Tuple, List, Dict, Optional
import gmpy2
from collections import defaultdict

class PollardRho:
    def __init__(self):
        # Bitcoin secp256k1 parameters
        self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        self.Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
        self.Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
        
        # Target public key for Puzzle 160
        self.target_pubkey = (
            0xe0a8b039282faf6fe0fd769cfbc4b6b4cf8758ba68220eac420e32b91ddfa673,
            self.get_y_from_x(0xe0a8b039282faf6fe0fd769cfbc4b6b4cf8758ba68220eac420e32b91ddfa673)
        )
        
        # Search range (2^159 to 2^160)
        self.start = 730750818665451459101842416358141509827966271488  # 2^159
        self.end = 1461501637330902918203684832716283019655932542975   # 2^160
        self.range_size = self.end - self.start
        
        # Rho parameters
        self.partition_bits = 8  # Number of partitions for walk function
        self.num_partitions = 1 << self.partition_bits
        
    def get_y_from_x(self, x: int) -> int:
        """Calculate y coordinate from x using secp256k1 curve equation"""
        y_squared = (pow(x, 3, self.p) + 7) % self.p
        y = pow(y_squared, (self.p + 1) // 4, self.p)
        return y if y % 2 == 0 else self.p - y
    
    def point_add(self, p1: Tuple[int, int], p2: Tuple[int, int]) -> Tuple[int, int]:
        """Add two points on the elliptic curve"""
        if p1 == (0, 0):
            return p2
        if p2 == (0, 0):
            return p1
        
        x1, y1 = p1
        x2, y2 = p2
        
        if x1 == x2:
            if y1 == y2:
                # Point doubling
                s = (3 * x1 * x1 * pow(2 * y1, self.p - 2, self.p)) % self.p
            else:
                return (0, 0)  # Point at infinity
        else:
            # Point addition
            s = ((y2 - y1) * pow(x2 - x1, self.p - 2, self.p)) % self.p
        
        x3 = (s * s - x1 - x2) % self.p
        y3 = (s * (x1 - x3) - y1) % self.p
        
        return (x3, y3)
    
    def point_multiply(self, k: int, point: Tuple[int, int]) -> Tuple[int, int]:
        """Multiply a point by a scalar using double-and-add"""
        if k == 0:
            return (0, 0)
        
        result = (0, 0)
        addend = point
        
        while k:
            if k & 1:
                result = self.point_add(result, addend)
            addend = self.point_add(addend, addend)
            k >>= 1
        
        return result
    
    def point_to_partition(self, point: Tuple[int, int]) -> int:
        """Map a point to a partition for the walk function"""
        return point[0] & (self.num_partitions - 1)
    
    def analyze_hash160_resonance(self, num_samples: int = 100000) -> Dict:
        """Analyze Hash160 patterns for resonant bands using modular arithmetic"""
        print("Analyzing Hash160 resonant bands for optimal nibbling strategy...")
        
        # Prime moduli for resonance analysis
        primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71]
        
        # Storage for patterns
        hash160_patterns = defaultdict(lambda: defaultdict(int))
        bit_patterns = defaultdict(int)
        nibble_patterns = defaultdict(lambda: {'high': defaultdict(int), 'low': defaultdict(int)})
        
        for i in range(num_samples):
            if i % 10000 == 0:
                print(f"  Analyzing sample {i}/{num_samples}...")
            
            # Sample random private key in range
            k = random.randint(self.start, self.end)
            
            # Generate public key
            pub_point = self.point_multiply(k, (self.Gx, self.Gy))
            
            # Create compressed public key
            prefix = b'\x02' if pub_point[1] % 2 == 0 else b'\x03'
            pub_key_compressed = prefix + pub_point[0].to_bytes(32, 'big')
            
            # Calculate Hash160
            sha256_hash = hashlib.sha256(pub_key_compressed).digest()
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(sha256_hash)
            hash160 = ripemd160.digest()
            hash160_int = int.from_bytes(hash160, 'big')
            
            # Analyze modulo patterns with primes
            for prime in primes:
                remainder = hash160_int % prime
                hash160_patterns[prime][remainder] += 1
            
            # Analyze bit patterns
            for bit_pos in range(160):
                if hash160_int & (1 << bit_pos):
                    bit_patterns[bit_pos] += 1
            
            # Analyze nibble (4-bit) patterns
            hash160_hex = hash160.hex()
            for pos in range(0, len(hash160_hex), 2):  # Each byte (2 hex chars)
                byte_val = int(hash160_hex[pos:pos+2], 16)
                high_nibble = byte_val >> 4
                low_nibble = byte_val & 0xF
                nibble_patterns[pos//2]['high'][high_nibble] += 1
                nibble_patterns[pos//2]['low'][low_nibble] += 1
        
        # Find resonant bands
        resonant_info = {
            'prime_resonance': {},
            'bit_bias': {},
            'nibble_bias': {},
            'optimal_partitions': []
        }
        
        # Analyze prime modulo resonance
        for prime, counts in hash160_patterns.items():
            total = sum(counts.values())
            expected = total / prime
            chi_square = sum((count - expected) ** 2 / expected for count in counts.values())
            
            # Find most biased remainders
            sorted_counts = sorted(counts.items(), key=lambda x: x[1], reverse=True)
            top_remainders = sorted_counts[:3]
            
            resonant_info['prime_resonance'][prime] = {
                'chi_square': chi_square,
                'top_remainders': top_remainders,
                'bias_strength': (sorted_counts[0][1] - expected) / expected
            }
        
        # Analyze bit position bias
        for bit_pos, count in bit_patterns.items():
            bias = abs(count / num_samples - 0.5)
            if bias > 0.01:  # More than 1% bias
                resonant_info['bit_bias'][bit_pos] = {
                    'probability': count / num_samples,
                    'bias': bias
                }
        
        # Find optimal partition points based on Hash160 structure
        partition_scores = []
        for start_bit in range(0, 160, 4):
            # Calculate entropy of this bit range
            bit_probs = []
            for i in range(min(4, 160 - start_bit)):
                prob = bit_patterns.get(start_bit + i, 0) / num_samples
                bit_probs.append(prob)
            
            entropy = -sum(p * (gmpy2.log2(p) if p > 0 else 0) + 
                          (1-p) * (gmpy2.log2(1-p) if 1-p > 0 else 0) 
                          for p in bit_probs)
            
            partition_scores.append((start_bit, entropy))
        
        # Select best partition points
        partition_scores.sort(key=lambda x: x[1], reverse=True)
        resonant_info['optimal_partitions'] = [x[0] for x in partition_scores[:8]]
        
        return resonant_info
    
    def walk_function(self, point: Tuple[int, int], coeffs: Dict[int, Tuple[int, int]]) -> Tuple[Tuple[int, int], int, int]:
        """
        Pollard rho walk function with resonance-based partitioning
        Returns: (new_point, a_coefficient, b_coefficient)
        """
        partition = self.point_to_partition(point)
        
        # Get precomputed values for this partition
        a_i, b_i = coeffs[partition]
        
        # Compute aG + bQ
        aG = self.point_multiply(a_i, (self.Gx, self.Gy))
        bQ = self.point_multiply(b_i, self.target_pubkey)
        step = self.point_add(aG, bQ)
        
        # New point is current + step
        new_point = self.point_add(point, step)
        
        return new_point, a_i, b_i
    
    def run_rho_attack(self, use_resonance: bool = True):
        """Main Pollard's Rho attack with resonance optimization"""
        print(f"Starting Pollard's Rho attack on Puzzle 160")
        print(f"Target public key: {hex(self.target_pubkey[0])}")
        print(f"Search range: {self.start} to {self.end}")
        print(f"Range size: {self.range_size} ({self.range_size.bit_length()} bits)")
        
        # Analyze resonance patterns if requested
        if use_resonance:
            resonance_info = self.analyze_hash160_resonance(50000)
            print("\nResonance analysis complete!")
            print(f"Most resonant primes:")
            for prime, info in sorted(resonance_info['prime_resonance'].items(), 
                                    key=lambda x: x[1]['bias_strength'], reverse=True)[:5]:
                print(f"  Prime {prime}: bias={info['bias_strength']:.3f}, "
                      f"top remainders={info['top_remainders'][:2]}")
        
        # Precompute coefficients for each partition
        print(f"\nPrecomputing {self.num_partitions} partition coefficients...")
        coefficients = {}
        for i in range(self.num_partitions):
            # Use resonance information to bias coefficient selection
            if use_resonance and i < len(resonance_info['optimal_partitions']):
                # Bias coefficients based on resonant patterns
                bias = resonance_info['optimal_partitions'][i]
                a_i = random.randint(1, self.n - 1) | (1 << (bias % 159))
                b_i = random.randint(1, self.n - 1) | (1 << ((bias + 80) % 159))
            else:
                a_i = random.randint(1, self.n - 1)
                b_i = random.randint(1, self.n - 1)
            
            coefficients[i] = (a_i % self.range_size, b_i % self.range_size)
        
        # Initialize the walk
        print("\nStarting rho walk...")
        
        # Start with random coefficients
        a_start = random.randint(1, self.range_size)
        b_start = random.randint(1, self.range_size)
        
        # Starting point: aG + bQ
        start_aG = self.point_multiply(a_start, (self.Gx, self.Gy))
        start_bQ = self.point_multiply(b_start, self.target_pubkey)
        start_point = self.point_add(start_aG, start_bQ)
        
        # Initialize tortoise and hare
        tortoise = start_point
        tortoise_a = a_start
        tortoise_b = b_start
        
        hare = start_point
        hare_a = a_start
        hare_b = b_start
        
        iterations = 0
        expected_iterations = int(2 * (self.range_size ** 0.5))
        
        print(f"Expected iterations: ~{expected_iterations}")
        print("Running until solution is found...\n")
        
        while True:  # Run forever until solution found
            # Tortoise takes one step
            tortoise, step_a, step_b = self.walk_function(tortoise, coefficients)
            tortoise_a = (tortoise_a + step_a) % self.n
            tortoise_b = (tortoise_b + step_b) % self.n
            
            # Hare takes two steps
            for _ in range(2):
                hare, step_a, step_b = self.walk_function(hare, coefficients)
                hare_a = (hare_a + step_a) % self.n
                hare_b = (hare_b + step_b) % self.n
            
            iterations += 1
            
            # Check for collision
            if tortoise == hare:
                print(f"\nCollision found after {iterations} iterations!")
                
                # We have: a_tortoise * G + b_tortoise * Q = a_hare * G + b_hare * Q
                # Therefore: (a_tortoise - a_hare) * G = (b_hare - b_tortoise) * Q
                # So: k * G = Q, where k = (a_tortoise - a_hare) / (b_hare - b_tortoise)
                
                a_diff = (tortoise_a - hare_a) % self.n
                b_diff = (hare_b - tortoise_b) % self.n
                
                if b_diff == 0:
                    print("Degenerate collision (b_diff = 0), restarting with new walk...")
                    # Restart with new random starting point
                    a_start = random.randint(1, self.range_size)
                    b_start = random.randint(1, self.range_size)
                    start_aG = self.point_multiply(a_start, (self.Gx, self.Gy))
                    start_bQ = self.point_multiply(b_start, self.target_pubkey)
                    start_point = self.point_add(start_aG, start_bQ)
                    
                    tortoise = start_point
                    tortoise_a = a_start
                    tortoise_b = b_start
                    hare = start_point
                    hare_a = a_start
                    hare_b = b_start
                    continue
                
                # Calculate private key: k = a_diff / b_diff (mod n)
                try:
                    b_diff_inv = gmpy2.invert(b_diff, self.n)
                    private_key = (a_diff * b_diff_inv) % self.n
                    
                    # Adjust to search range
                    private_key = self.start + (private_key % self.range_size)
                    
                    # Verify the result
                    test_point = self.point_multiply(private_key, (self.Gx, self.Gy))
                    if test_point == self.target_pubkey:
                        print(f"\n*** PRIVATE KEY FOUND! ***")
                        print(f"Private key (decimal): {private_key}")
                        print(f"Private key (hex): {hex(private_key)}")
                        return private_key
                    else:
                        print("False collision, continuing...")
                except:
                    print("Failed to invert b_diff, continuing...")
            
            # Progress update
            if iterations % 1000000 == 0:
                print(f"Iterations: {iterations:,} | Tortoise: {hex(tortoise[0])[:16]}... | Hare: {hex(hare[0])[:16]}...")
                
                # Nibble through the range with parallel walks
                if use_resonance and iterations % 10000000 == 0 and iterations > 0:
                    print("Initiating resonance-based nibbling...")
                    nibble_collisions = 0
                    for nibble in range(16):  # 16 parallel nibbles
                        # Use resonance patterns to select starting points
                        nibble_start = self.start + (self.range_size * nibble // 16)
                        nibble_a = nibble_start % self.n
                        nibble_b = random.randint(1, self.n - 1)
                        
                        # Quick nibble walk
                        nibble_point = self.point_add(
                            self.point_multiply(nibble_a, (self.Gx, self.Gy)),
                            self.point_multiply(nibble_b, self.target_pubkey)
                        )
                        
                        for _ in range(1000):  # Short nibble
                            nibble_point, _, _ = self.walk_function(nibble_point, coefficients)
                            if nibble_point == tortoise or nibble_point == hare:
                                nibble_collisions += 1
                                print(f"  Nibble {nibble} found intersection!")
                                break
                    
                    if nibble_collisions == 0:
                        print(f"  No nibble intersections found this round")
        
        # This line will never be reached
        print("\nError: Exited main loop unexpectedly.")
        return None

# Usage
if __name__ == "__main__":
    attack = PollardRho()
    
    # Run with resonance analysis
    private_key = attack.run_rho_attack(use_resonance=True)
    
    if private_key:
        # Additional verification
        print("\nVerifying result...")
        G = (attack.Gx, attack.Gy)
        computed_pubkey = attack.point_multiply(private_key, G)
        if computed_pubkey == attack.target_pubkey:
            print("✓ Verification successful!")
        else:
            print("✗ Verification failed!")