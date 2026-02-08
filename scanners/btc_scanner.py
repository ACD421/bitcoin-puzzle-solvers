import tkinter as tk
from tkinter import ttk, font
import hashlib

# Base58 alphabet used in Bitcoin
BASE58_ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'

class BitcoinAddressGenerator:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Bitcoin P2PKH Address Generator (Uncompressed)")
        self.window.geometry("1200x700")
        self.window.configure(bg='#0d1117')
        
        # Define fonts
        self.title_font = font.Font(family="Consolas", size=16, weight="bold")
        self.header_font = font.Font(family="Consolas", size=12, weight="bold")
        self.label_font = font.Font(family="Consolas", size=9, weight="bold")
        self.value_font = font.Font(family="Courier New", size=8)
        self.large_font = font.Font(family="Consolas", size=11)
        
        self.setup_ui()
        self.bind_events()
        
    def setup_ui(self):
        # Main container
        main_frame = tk.Frame(self.window, bg='#0d1117')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Title
        title_label = tk.Label(main_frame, text="Bitcoin P2PKH Address Generator (Uncompressed)",
                              font=self.title_font, bg='#0d1117', fg='#58a6ff')
        title_label.pack(pady=(0, 15))
        
        # Top section - Seed and Address side by side
        top_frame = tk.Frame(main_frame, bg='#0d1117')
        top_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Left side - Seed Input
        seed_frame = tk.Frame(top_frame, bg='#161b22', relief=tk.RAISED, bd=2)
        seed_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        seed_label = tk.Label(seed_frame, text="🔑 SEED INPUT", font=self.header_font, 
                             bg='#161b22', fg='#f0883e')
        seed_label.pack(pady=(10, 5))
        
        self.seed_entry = tk.Entry(seed_frame, font=self.large_font, bg='#0d1117', 
                                  fg='#c9d1d9', insertbackground='#58a6ff', bd=2, relief=tk.SOLID)
        self.seed_entry.pack(fill=tk.X, padx=15, pady=(5, 15))
        
        # Right side - Bitcoin Address
        address_frame = tk.Frame(top_frame, bg='#161b22', relief=tk.RAISED, bd=2)
        address_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        address_label = tk.Label(address_frame, text="₿ BITCOIN ADDRESS", font=self.header_font, 
                                bg='#161b22', fg='#56d364')
        address_label.pack(pady=(10, 5))
        
        self.address_display = tk.Text(address_frame, font=self.large_font, bg='#0d1117', 
                                      fg='#56d364', height=2, wrap=tk.WORD, bd=2, relief=tk.SOLID)
        self.address_display.pack(fill=tk.X, padx=15, pady=(5, 15))
        self.address_display.config(state=tk.DISABLED)
        
        # Pipeline visualization - Two columns
        pipeline_frame = tk.Frame(main_frame, bg='#0d1117')
        pipeline_frame.pack(fill=tk.BOTH, expand=True)
        
        # Left column
        left_column = tk.Frame(pipeline_frame, bg='#0d1117')
        left_column.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # Right column
        right_column = tk.Frame(pipeline_frame, bg='#0d1117')
        right_column.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Create pipeline steps
        # Left column steps
        self.create_step(left_column, "1️⃣ SHA256(seed) → Private Key", "private_key", "#ff7b72")
        self.create_step(left_column, "2️⃣ Private Key → Public Key (Uncompressed)", "public_key", "#79c0ff")
        self.create_step(left_column, "3️⃣ SHA256(Public Key)", "sha256_pubkey", "#bb8cff")
        self.create_step(left_column, "4️⃣ RIPEMD160(SHA256) → Hash160", "ripemd160", "#f778ba")
        
        # Right column steps
        self.create_step(right_column, "5️⃣ Version (0x00) + Hash160", "version_hash", "#ffa657")
        self.create_step(right_column, "6️⃣ Double SHA256 for Checksum", "double_sha", "#a5d6ff")
        self.create_step(right_column, "7️⃣ Checksum (first 4 bytes)", "checksum", "#79c0ff")
        self.create_step(right_column, "8️⃣ Base58 Encode → Address", "base58_process", "#56d364")
        
    def create_step(self, parent, title, widget_name, color):
        frame = tk.Frame(parent, bg='#161b22', relief=tk.RAISED, bd=1)
        frame.pack(fill=tk.X, pady=(0, 10))
        
        label = tk.Label(frame, text=title, font=self.label_font, bg='#161b22', fg=color)
        label.pack(anchor=tk.W, padx=10, pady=(8, 4))
        
        text_widget = tk.Text(frame, font=self.value_font, bg='#0d1117', fg=color, 
                             height=3, wrap=tk.WORD, relief=tk.SUNKEN, bd=1)
        text_widget.pack(fill=tk.X, padx=10, pady=(0, 8))
        text_widget.config(state=tk.DISABLED)
        setattr(self, widget_name + "_text", text_widget)
        
    def bind_events(self):
        self.seed_entry.bind('<KeyRelease>', lambda e: self.update_address())
        
    def update_text_widget(self, widget, text):
        widget.config(state=tk.NORMAL)
        widget.delete(1.0, tk.END)
        widget.insert(1.0, text)
        widget.config(state=tk.DISABLED)
        
    def update_address(self):
        seed = self.seed_entry.get()
        if not seed:
            self.clear_outputs()
            return
            
        try:
            # Step 1: SHA256 of seed to get private key
            private_key_bytes = hashlib.sha256(seed.encode()).digest()
            self.update_text_widget(self.private_key_text, 
                                  f"{private_key_bytes.hex()}\n[32 bytes]")
            
            # Step 2: Generate public key (uncompressed)
            public_key = self.private_key_to_public_key(private_key_bytes)
            pub_hex = public_key.hex()
            self.update_text_widget(self.public_key_text, 
                                  f"04 (prefix)\n{pub_hex[2:66]} (X)\n{pub_hex[66:]} (Y)")
            
            # Step 3: SHA256 of public key
            sha256_pubkey = hashlib.sha256(public_key).digest()
            self.update_text_widget(self.sha256_pubkey_text, 
                                  f"{sha256_pubkey.hex()}")
            
            # Step 4: RIPEMD160 of SHA256
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(sha256_pubkey)
            pubkey_hash = ripemd160.digest()
            self.update_text_widget(self.ripemd160_text, 
                                  f"{pubkey_hash.hex()}\n[20 bytes]")
            
            # Step 5: Add version byte
            version_and_hash = b'\x00' + pubkey_hash
            self.update_text_widget(self.version_hash_text, 
                                  f"00{pubkey_hash.hex()}\n[21 bytes]")
            
            # Step 6: Double SHA256
            first_sha = hashlib.sha256(version_and_hash).digest()
            double_sha = hashlib.sha256(first_sha).digest()
            self.update_text_widget(self.double_sha_text, 
                                  f"{double_sha.hex()}")
            
            # Step 7: Checksum
            checksum = double_sha[:4]
            self.update_text_widget(self.checksum_text, 
                                  f"{checksum.hex()}")
            
            # Step 8: Base58 encoding
            payload = version_and_hash + checksum
            address = self.base58_encode(payload)
            self.update_text_widget(self.base58_process_text, 
                                  f"Payload: {payload.hex()[:32]}...\nAddress: {address}")
            
            # Update main address display
            self.update_text_widget(self.address_display, address)
            
        except Exception as e:
            self.clear_outputs()
            self.update_text_widget(self.address_display, f"Error: {str(e)}")
    
    def clear_outputs(self):
        widgets = ['private_key_text', 'public_key_text', 'sha256_pubkey_text', 
                  'ripemd160_text', 'version_hash_text', 'double_sha_text', 
                  'checksum_text', 'base58_process_text', 'address_display']
        for widget in widgets:
            self.update_text_widget(getattr(self, widget), '')
    
    def base58_encode(self, data):
        """Encode bytes to Base58"""
        # Convert bytes to integer
        num = int.from_bytes(data, 'big')
        
        # Encode to base58
        encoded = ''
        while num > 0:
            num, remainder = divmod(num, 58)
            encoded = BASE58_ALPHABET[remainder] + encoded
        
        # Add leading '1's for leading zero bytes
        for byte in data:
            if byte == 0:
                encoded = '1' + encoded
            else:
                break
                
        return encoded
    
    def mod_inverse(self, a, m):
        """Extended Euclidean Algorithm for finding modular inverse"""
        if a < 0:
            a = (a % m + m) % m
        g, x, _ = self.extended_gcd(a, m)
        if g != 1:
            raise Exception('Modular inverse does not exist')
        return x % m
    
    def extended_gcd(self, a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = self.extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    def private_key_to_public_key(self, private_key):
        """Convert private key to uncompressed public key using secp256k1"""
        # secp256k1 parameters
        p = 0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f
        n = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141
        Gx = 0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798
        Gy = 0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8
        
        # Convert private key to integer
        d = int.from_bytes(private_key, 'big')
        
        # Point operations
        def point_double(x, y):
            """Double a point on the elliptic curve"""
            s = (3 * x * x * self.mod_inverse(2 * y, p)) % p
            x_new = (s * s - 2 * x) % p
            y_new = (s * (x - x_new) - y) % p
            return x_new, y_new
        
        def point_add(x1, y1, x2, y2):
            """Add two points on the elliptic curve"""
            if x1 == x2 and y1 == y2:
                return point_double(x1, y1)
            s = ((y2 - y1) * self.mod_inverse(x2 - x1, p)) % p
            x_new = (s * s - x1 - x2) % p
            y_new = (s * (x1 - x_new) - y1) % p
            return x_new, y_new
        
        # Scalar multiplication using double-and-add
        def scalar_mult(k, x, y):
            """Multiply a point by a scalar"""
            if k == 0:
                return None, None
            
            # Binary representation of k
            bits = bin(k)[2:]
            
            # Start with the point itself
            res_x, res_y = x, y
            
            # Process each bit
            for bit in bits[1:]:
                res_x, res_y = point_double(res_x, res_y)
                if bit == '1':
                    res_x, res_y = point_add(res_x, res_y, x, y)
            
            return res_x, res_y
        
        # Calculate public key point
        pub_x, pub_y = scalar_mult(d, Gx, Gy)
        
        # Uncompressed format: 0x04 + x + y (65 bytes total)
        public_key = b'\x04' + pub_x.to_bytes(32, 'big') + pub_y.to_bytes(32, 'big')
        
        return public_key
    
    def run(self):
        self.window.mainloop()

if __name__ == "__main__":
    app = BitcoinAddressGenerator()
    app.run()