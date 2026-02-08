#!/usr/bin/env python3

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# Puzzle 160 public key x-coordinate
pub_x = 0xe0a8b039282faf6fe0fd769cfbc4b6b4cf8758ba68220eac420e32b91ddfa673

# Calculate target signature
target = pow(pub_x, 16, n)
print(f"Target signature: {hex(target)}")
print(f"Starting search...\n")

def modinv(a, m):
    return pow(a, m - 2, m)

def point_double(px, py):
    s = (3 * px * px * modinv(2 * py, p)) % p
    px2 = (s * s - 2 * px) % p
    py2 = (s * (px - px2) - py) % p
    return px2, py2

def point_add(px1, py1, px2, py2):
    if px1 == px2:
        if py1 == py2:
            return point_double(px1, py1)
        else:
            return None
    s = ((py2 - py1) * modinv(px2 - px1, p)) % p
    px3 = (s * s - px1 - px2) % p
    py3 = (s * (px1 - px3) - py1) % p
    return px3, py3

def multiply_G_by(k):
    if k == 0:
        return None
    elif k == 1:
        return Gx, Gy
    
    bits = bin(k)[2:]
    px, py = Gx, Gy
    
    for bit in bits[1:]:
        px, py = point_double(px, py)
        if bit == '1':
            px, py = point_add(px, py, Gx, Gy)
    
    return px, py

# Main search
for a in range(65536):
    if a % 1000 == 0:
        print(f"Checking a = {a}")
    
    point = multiply_G_by(a)
    if point is None:
        continue
    
    px, py = point
    sig = pow(px, 16, n)
    
    if sig == target:
        print(f"\n{'='*60}")
        print(f"*** FOUND MATCH! ***")
        print(f"a = {a}")
        print(f"Point x = {hex(px)}")
        print(f"Point y = {hex(py)}")
        print(f"Signature matches: {hex(sig)[:50]}...")
        print(f"\nNext: Use a = {a} to determine b")
        print(f"k = {a} + b*65536")
        print(f"{'='*60}")
        
        # Optional: Calculate omega for the full solution
        # Find 16th root of unity
        for g in range(3, 100):
            omega = pow(g, (n - 1) // 16, n)
            if pow(omega, 16, n) == 1 and pow(omega, 8, n) != 1:
                print(f"\nomega = {hex(omega)}")
                break
        
        print(f"\nFormula: k = ({a} + b*65536) * omega^(16-i)")
        print("Try different values of i (0-15) to find the complete key")
        
        # Save result to file
        with open("puzzle160_a_found.txt", "w") as f:
            f.write(f"a = {a}\n")
            f.write(f"px = {hex(px)}\n")
            f.write(f"py = {hex(py)}\n")
            f.write(f"signature = {hex(sig)}\n")
            f.write(f"omega = {hex(omega)}\n")
        
        print("\nResult saved to puzzle160_a_found.txt")
        break
else:
    print("No match found in range 0-65535")

print("\nDone!")