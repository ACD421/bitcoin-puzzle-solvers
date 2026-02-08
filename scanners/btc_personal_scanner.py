#!/usr/bin/env python3
"""
PHP MICROTIME PATTERN SEARCH
Based on Jed McCaleb's PHP/C background at Mt. Gox
Focuses on microsecond precision timestamps
"""

import hashlib
import time
from datetime import datetime, timedelta
from decimal import Decimal

# BitcoinAddressGenerator class (UNCOMPRESSED keys for 2011)
class BitcoinAddressGenerator:
    """Bitcoin address generation with UNCOMPRESSED keys (2011 style)"""
    
    P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
    Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
    
    @staticmethod
    def modinv(a, m):
        if a < 0:
            a = (a % m + m) % m
        g, x, _ = BitcoinAddressGenerator.extended_gcd(a, m)
        if g != 1:
            raise Exception('Modular inverse does not exist')
        return x % m
    
    @staticmethod
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = BitcoinAddressGenerator.extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    @staticmethod
    def point_add(p1, p2):
        P = BitcoinAddressGenerator.P
        if p1 is None:
            return p2
        if p2 is None:
            return p1
        x1, y1 = p1
        x2, y2 = p2
        if x1 == x2:
            if y1 == y2:
                s = (3 * x1 * x1 * BitcoinAddressGenerator.modinv(2 * y1, P)) % P
            else:
                return None
        else:
            s = ((y2 - y1) * BitcoinAddressGenerator.modinv(x2 - x1, P)) % P
        x3 = (s * s - x1 - x2) % P
        y3 = (s * (x1 - x3) - y1) % P
        return (x3, y3)
    
    @staticmethod
    def scalar_mult(k, point):
        if k == 0:
            return None
        if k == 1:
            return point
        if k < 0:
            return BitcoinAddressGenerator.scalar_mult(-k, (point[0], -point[1]))
        result = None
        addend = point
        while k:
            if k & 1:
                result = BitcoinAddressGenerator.point_add(result, addend)
            addend = BitcoinAddressGenerator.point_add(addend, addend)
            k >>= 1
        return result
    
    @staticmethod
    def private_key_to_public_key(private_key_bytes):
        private_key_int = int.from_bytes(private_key_bytes, 'big')
        if private_key_int == 0 or private_key_int >= BitcoinAddressGenerator.N:
            return None
        point = BitcoinAddressGenerator.scalar_mult(
            private_key_int,
            (BitcoinAddressGenerator.Gx, BitcoinAddressGenerator.Gy)
        )
        if point is None:
            return None
        x, y = point
        return b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
    
    @staticmethod
    def public_key_to_address(public_key_bytes):
        sha256_hash = hashlib.sha256(public_key_bytes).digest()
        ripemd160 = hashlib.new('ripemd160')
        ripemd160.update(sha256_hash)
        hash160 = ripemd160.digest()
        versioned = b'\x00' + hash160
        checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
        address_bytes = versioned + checksum
        return BitcoinAddressGenerator.base58_encode(address_bytes)
    
    @staticmethod
    def base58_encode(data):
        alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
        num = int.from_bytes(data, 'big')
        encoded = ''
        while num > 0:
            num, remainder = divmod(num, 58)
            encoded = alphabet[remainder] + encoded
        for byte in data:
            if byte == 0:
                encoded = '1' + encoded
            else:
                break
        return encoded

def test_pattern(pattern, target):
    """Test a pattern and return address"""
    private_key = hashlib.sha256(pattern.encode('utf-8')).digest()
    public_key = BitcoinAddressGenerator.private_key_to_public_key(private_key)
    if not public_key:
        return None
    return BitcoinAddressGenerator.public_key_to_address(public_key)

def php_microtime_search():
    """Search patterns based on PHP microtime() format"""
    
    print("🔍 PHP MICROTIME PATTERN SEARCH")
    print("="*60)
    print("Jed McCaleb used PHP - searching microtime() formats...")
    print()
    
    target = input("Enter your Bitcoin address: ").strip()
    attempts = 0
    
    # Key timestamps from your data
    base_timestamps = [
        1298895840,  # Your closest match
        1298982540,  # From transaction pattern  
        1298958379,  # March 1, 2011 block time
        1298937300,  # From other patterns
        1298939340,
    ]
    
    # PHP microtime formats
    print("\nTesting PHP microtime() patterns...")
    print("PHP formats: microtime(true) = 1298895840.123456")
    print("-"*60)
    
    # Test each base timestamp with microseconds
    for base_ts in base_timestamps:
        print(f"\nTesting timestamp {base_ts} with microseconds...")
        
        # PHP microtime() returns up to 6 decimal places
        for us in range(0, 1000000, 1):  # All microseconds
            # Create PHP-style microtime
            microtime = f"{base_ts}.{us:06d}"
            
            patterns = [
                # Just the microtime
                microtime,
                
                # With Mt. Gox prefixes (Jed era)
                f"mtgox-{microtime}",
                f"MtGox-{microtime}",
                f"mtgox_{microtime}",
                f"MTGOX-{microtime}",
                
                # With transaction identifiers
                f"tx-{microtime}",
                f"TX-{microtime}",
                f"transaction-{microtime}",
                
                # PHP-style with underscores (common in PHP)
                f"mtgox_tx_{microtime}",
                f"mt_gox_{microtime}",
                
                # With user ID (u8 from your pattern)
                f"mtgox-u8-{microtime}",
                f"mtgox-user8-{microtime}",
                f"u8-{microtime}",
                
                # Your exact pattern structure with microseconds
                f"Mtgox-Tx.u8_{microtime}",
                f"Mtgox-Tx.u8_{base_ts}.{us:06d}",
                
                # PHP array style (common in PHP apps)
                f"mtgox[{microtime}]",
                f"tx[{microtime}]",
                
                # C-style formats (since Bitcoin was in C)
                f"tx_{base_ts}_{us:06d}",
                f"TX{base_ts}.{us:06d}",
            ]
            
            # Also try with truncated microseconds (PHP sometimes shows less)
            if us % 1000 == 0:  # Every millisecond
                for decimals in [1, 2, 3, 4, 5]:
                    truncated = f"{base_ts}.{str(us).zfill(6)[:decimals]}"
                    patterns.extend([
                        truncated,
                        f"mtgox-{truncated}",
                        f"tx-{truncated}",
                        f"Mtgox-Tx.u8_{truncated}"
                    ])
            
            for pattern in patterns:
                attempts += 1
                address = test_pattern(pattern, target)
                
                if attempts % 50000 == 0:
                    print(f"Attempts: {attempts:,} | Testing: {pattern}")
                
                if address == target:
                    print("\n" + "="*60)
                    print("🎉 FOUND WITH PHP MICROTIME! 🎉")
                    print("="*60)
                    print(f"Secret: {pattern}")
                    print(f"Private Key: {hashlib.sha256(pattern.encode()).hexdigest()}")
                    print(f"Address: {address}")
                    print(f"Microtime: {microtime}")
                    return True
                
                if address and address[:6] == target[:6]:
                    match_len = sum(1 for a, b in zip(address, target) if a == b)
                    print(f"\nClose match ({match_len} chars): {address}")
                    print(f"Pattern: {pattern}")
                    print(f"Microtime: {microtime}")
    
    # Also test actual C gettimeofday() format
    print("\n\nTesting C gettimeofday() formats...")
    
    start = datetime(2011, 2, 28)
    end = datetime(2011, 3, 1, 8, 0, 0)
    
    current = start
    while current <= end:
        # C often uses seconds + microseconds separately
        ts_sec = int(current.timestamp())
        
        for us in range(0, 1000000, 100):  # Sample every 100 microseconds
            patterns = [
                # C struct timeval style
                f"{ts_sec}.{us}",
                f"{ts_sec}:{us}",
                f"{ts_sec},{us}",
                f"tv_sec={ts_sec},tv_usec={us}",
                
                # Common C patterns
                f"time_{ts_sec}_{us}",
                f"timestamp_{ts_sec}_{us}",
                
                # With Mt. Gox context
                f"mtgox_{ts_sec}_{us}",
                f"MtGox.{ts_sec}.{us}",
            ]
            
            for pattern in patterns:
                attempts += 1
                address = test_pattern(pattern, target)
                
                if address == target:
                    print(f"\nFOUND with C format: {pattern}")
                    return True
        
        current += timedelta(minutes=5)
    
    # Test epoch microseconds (single large number)
    print("\n\nTesting epoch microseconds (PHP microtime * 1000000)...")
    
    for base_ts in base_timestamps:
        # PHP sometimes uses epoch microseconds as integer
        epoch_us_base = base_ts * 1000000
        
        for offset in range(0, 1000000, 1000):
            epoch_us = epoch_us_base + offset
            
            patterns = [
                str(epoch_us),
                f"mtgox-{epoch_us}",
                f"tx-{epoch_us}",
                f"MT{epoch_us}",
            ]
            
            for pattern in patterns:
                attempts += 1
                address = test_pattern(pattern, target)
                
                if address == target:
                    print(f"\nFOUND with epoch microseconds: {pattern}")
                    return True
    
    print(f"\nCompleted {attempts:,} attempts")
    print("\nPHP microtime() insight was excellent! Also consider:")
    print("- PHP's uniqid() function (based on microtime)")
    print("- MySQL DATETIME with microseconds")
    print("- Custom Mt. Gox transaction IDs with embedded timestamps")

if __name__ == "__main__":
    php_microtime_search()