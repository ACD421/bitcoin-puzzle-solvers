#!/usr/bin/env python3
import hashlib
import base58

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# Puzzle 160
TARGET_ADDRESS = "1NBC8uXJy1GiJ6drkiZa1WuKn51ps7EPTv"
pub_x = 0xe0a8b039282faf6fe0fd769cfbc4b6b4cf8758ba68220eac420e32b91ddfa673

print("=== 16-FOLD ATTACK ===\n")

def modinv(a, m):
    return pow(a, m - 2, m)

# Find primitive 16th root of unity
exponent = (n - 1) // 16
for base in [3, 5, 7, 11]:
    omega = pow(base, exponent, n)
    if pow(omega, 16, n) == 1 and pow(omega, 8, n) != 1:
        break

omega_powers = [pow(omega, i, n) for i in range(16)]

def point_double(px, py):
    s = (3 * px * px * modinv(2 * py, p)) % p
    px2 = (s * s - 2 * px) % p
    py2 = (s * (px - px2) - py) % p
    return px2, py2

def point_add(px1, py1, px2, py2):
    if px1 == px2:
        return point_double(px1, py1) if py1 == py2 else None
    s = ((py2 - py1) * modinv(px2 - px1, p)) % p
    px3 = (s * s - px1 - px2) % p
    py3 = (s * (px1 - px3) - py1) % p
    return px3, py3

def multiply_G_by(k):
    if k == 0: return None
    if k == 1: return Gx, Gy
    
    k = k % n
    bits = bin(k)[2:]
    px, py = Gx, Gy
    
    for bit in bits[1:]:
        px, py = point_double(px, py)
        if bit == '1':
            px, py = point_add(px, py, Gx, Gy)
    
    return px, py

# Calculate target invariant
target_invariant = pow(pub_x, 16, n)
print(f"Target x^16 invariant: {hex(target_invariant)[:40]}...")

found_matches = []

# Search all 65536 values
print("\nSearching 65536 values...\n")
for a in range(65536):
    if a % 10000 == 0:
        print(f"Progress: {a}/65536")
    
    point = multiply_G_by(a)
    if not point:
        continue
    
    px, py = point
    
    # Check invariant
    if pow(px, 16, n) == target_invariant:
        found_matches.append((a, px, py))
        print(f"  Match #{len(found_matches)}: a = {a}")

print(f"\nFound {len(found_matches)} matches (should be 16)")

# Each match represents a member of the equivalence class
# The actual private key is one of these transformed appropriately
print("\nChecking which gives the actual public key...")

for a, px, py in found_matches:
    # The relationship is: there exists some k such that k*G = pub_key
    # and k = a + b*65536 for some b
    
    # Direct check: does extending this `a` give us the public key?
    # We need k such that k ≡ a (mod 65536) and k*G = pub_key
    
    # Since we found a match in the equivalence class,
    # the actual k is related through the omega transformation
    
    for i in range(16):
        # Test if this omega power relates our found point to the target
        # If (a*omega^i)*G equals our public key (for appropriate scaling)
        
        test_k = (a * omega_powers[i]) % n
        test_point = multiply_G_by(test_k)
        
        if test_point and test_point[0] == pub_x:
            print(f"\n*** FOUND! ***")
            print(f"k = {test_k}")
            print(f"k (hex) = {hex(test_k)}")
            print(f"From a = {a}, omega^{i}")
            
            # Verify it's the right address
            y_squared = (pow(pub_x, 3, p) + 7) % p
            pub_y = pow(y_squared, (p + 1) // 4, p)
            if pub_y % 2 != 0:
                pub_y = p - pub_y
            
            prefix = b'\x02'
            pubkey = prefix + pub_x.to_bytes(32, 'big')
            sha = hashlib.sha256(pubkey).digest()
            ripe = hashlib.new('ripemd160', sha).digest()
            versioned = b'\x00' + ripe
            checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
            addr = base58.b58encode(versioned + checksum).decode()
            
            if addr == TARGET_ADDRESS:
                print(f"✓ Address verified: {addr}")
                print("\n*** PUZZLE 160 SOLVED ***")
                
                with open("KEY.txt", "w") as f:
                    f.write(f"{test_k}\n")
                
                exit(0)

print("\nDone!")