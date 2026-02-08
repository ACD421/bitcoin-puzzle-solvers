/*
 * secp256k1_cuda.cu - Batch scalar multiplication for RTX 4070
 * 
 * Compile (Windows):
 *   nvcc -O3 -arch=sm_89 --shared -o secp256k1.dll secp256k1_cuda.cu
 *
 * Compile (Linux):
 *   nvcc -O3 -arch=sm_89 --shared -o secp256k1.so secp256k1_cuda.cu
 *
 * sm_89 = Ada Lovelace (RTX 4070)
 */

#include <stdint.h>
#include <stdio.h>

typedef unsigned __int128 uint128_t;

// 256-bit as 4x64 limbs (little-endian)
typedef struct { uint64_t d[4]; } u256;

// secp256k1: P = 2^256 - 2^32 - 977
__constant__ uint64_t P[4] = {
    0xFFFFFFFEFFFFFC2FULL, 0xFFFFFFFFFFFFFFFFULL,
    0xFFFFFFFFFFFFFFFFULL, 0xFFFFFFFFFFFFFFFFULL
};

// Precomputed G table (256 points)
__constant__ uint64_t GTX[256][4];  // G_TABLE[i].x
__constant__ uint64_t GTY[256][4];  // G_TABLE[i].y

// ============================================================
// DEVICE: 256-BIT MODULAR ARITHMETIC
// ============================================================

__device__ __forceinline__ int gte256(const uint64_t *a, const uint64_t *b) {
    for (int i = 3; i >= 0; i--) {
        if (a[i] > b[i]) return 1;
        if (a[i] < b[i]) return 0;
    }
    return 1;
}

__device__ void sub256(uint64_t *r, const uint64_t *a, const uint64_t *b) {
    uint64_t borrow = 0;
    for (int i = 0; i < 4; i++) {
        uint64_t bi = b[i] + borrow;
        borrow = (bi < borrow) || (a[i] < bi);
        r[i] = a[i] - bi;
    }
}

__device__ void add256(uint64_t *r, const uint64_t *a, const uint64_t *b) {
    uint64_t carry = 0;
    for (int i = 0; i < 4; i++) {
        uint128_t s = (uint128_t)a[i] + b[i] + carry;
        r[i] = (uint64_t)s;
        carry = (uint64_t)(s >> 64);
    }
}

__device__ void mod_p(uint64_t *r) {
    while (gte256(r, P)) sub256(r, r, P);
}

// Multiply mod P using secp256k1 reduction
__device__ void mul_mod_p(uint64_t *r, const uint64_t *a, const uint64_t *b) {
    uint64_t t[8] = {0};
    
    // Schoolbook multiply -> 512 bits
    for (int i = 0; i < 4; i++) {
        uint64_t carry = 0;
        for (int j = 0; j < 4; j++) {
            uint128_t p = (uint128_t)a[i] * b[j] + t[i+j] + carry;
            t[i+j] = (uint64_t)p;
            carry = (uint64_t)(p >> 64);
        }
        t[i+4] = carry;
    }
    
    // Reduce: high * (2^32 + 977) + low
    uint64_t c = 0;
    for (int i = 0; i < 4; i++) {
        uint128_t s = (uint128_t)t[i+4] * 0x1000003D1ULL + t[i] + c;
        r[i] = (uint64_t)s;
        c = (uint64_t)(s >> 64);
    }
    
    // Handle remaining carry
    while (c) {
        uint128_t s = (uint128_t)c * 0x1000003D1ULL + r[0];
        c = (uint64_t)(s >> 64);
        r[0] = (uint64_t)s;
        for (int i = 1; i < 4 && c; i++) {
            uint128_t sum = (uint128_t)r[i] + c;
            r[i] = (uint64_t)sum;
            c = (uint64_t)(sum >> 64);
        }
    }
    
    mod_p(r);
}

// Modular inverse via Fermat: a^(p-2) mod p
__device__ void inv_mod_p(uint64_t *r, const uint64_t *a) {
    // p-2 for secp256k1
    uint64_t exp[4] = {
        0xFFFFFFFEFFFFFC2DULL, 0xFFFFFFFFFFFFFFFFULL,
        0xFFFFFFFFFFFFFFFFULL, 0xFFFFFFFFFFFFFFFFULL
    };
    
    uint64_t base[4], result[4] = {1, 0, 0, 0};
    for (int i = 0; i < 4; i++) base[i] = a[i];
    
    for (int i = 0; i < 256; i++) {
        if ((exp[i/64] >> (i % 64)) & 1) {
            mul_mod_p(result, result, base);
        }
        mul_mod_p(base, base, base);
    }
    
    for (int i = 0; i < 4; i++) r[i] = result[i];
}

// ============================================================
// DEVICE: EC POINT OPERATIONS
// ============================================================

__device__ void ec_add(
    uint64_t *rx, uint64_t *ry, int *r_inf,
    const uint64_t *p1x, const uint64_t *p1y, int p1_inf,
    const uint64_t *p2x, const uint64_t *p2y, int p2_inf
) {
    if (p1_inf) {
        for (int i = 0; i < 4; i++) { rx[i] = p2x[i]; ry[i] = p2y[i]; }
        *r_inf = p2_inf;
        return;
    }
    if (p2_inf) {
        for (int i = 0; i < 4; i++) { rx[i] = p1x[i]; ry[i] = p1y[i]; }
        *r_inf = p1_inf;
        return;
    }
    
    // Check x1 == x2
    int same_x = 1;
    for (int i = 0; i < 4; i++) if (p1x[i] != p2x[i]) { same_x = 0; break; }
    
    uint64_t s[4], dx[4], dy[4], s2[4], x3[4], y3[4], tmp[4], inv[4];
    
    if (same_x) {
        // Check y1 == y2 (double) or y1 == -y2 (infinity)
        int same_y = 1;
        for (int i = 0; i < 4; i++) if (p1y[i] != p2y[i]) { same_y = 0; break; }
        
        if (!same_y) {
            *r_inf = 1;
            return;
        }
        
        // Point doubling: s = 3x² / 2y
        mul_mod_p(tmp, p1x, p1x);  // x²
        add256(s, tmp, tmp);       // 2x²
        mod_p(s);
        add256(s, s, tmp);         // 3x²
        mod_p(s);
        
        add256(tmp, p1y, p1y);     // 2y
        mod_p(tmp);
        inv_mod_p(inv, tmp);
        mul_mod_p(s, s, inv);
    } else {
        // Point addition: s = (y2-y1) / (x2-x1)
        if (gte256(p2y, p1y)) sub256(dy, p2y, p1y);
        else { add256(dy, p2y, P); sub256(dy, dy, p1y); }
        mod_p(dy);
        
        if (gte256(p2x, p1x)) sub256(dx, p2x, p1x);
        else { add256(dx, p2x, P); sub256(dx, dx, p1x); }
        mod_p(dx);
        
        inv_mod_p(inv, dx);
        mul_mod_p(s, dy, inv);
    }
    
    // x3 = s² - x1 - x2
    mul_mod_p(s2, s, s);
    if (gte256(s2, p1x)) sub256(x3, s2, p1x);
    else { add256(x3, s2, P); sub256(x3, x3, p1x); }
    if (gte256(x3, p2x)) sub256(x3, x3, p2x);
    else { add256(x3, x3, P); sub256(x3, x3, p2x); }
    mod_p(x3);
    
    // y3 = s(x1 - x3) - y1
    if (gte256(p1x, x3)) sub256(tmp, p1x, x3);
    else { add256(tmp, p1x, P); sub256(tmp, tmp, x3); }
    mul_mod_p(y3, s, tmp);
    
    if (gte256(y3, p1y)) sub256(y3, y3, p1y);
    else { add256(y3, y3, P); sub256(y3, y3, p1y); }
    mod_p(y3);
    
    for (int i = 0; i < 4; i++) { rx[i] = x3[i]; ry[i] = y3[i]; }
    *r_inf = 0;
}

// ============================================================
// MAIN KERNEL: Batch scalar multiplication
// ============================================================

__global__ void kernel_batch_mult(
    const uint64_t *scalars,  // Input: count * 4 uint64s
    uint64_t *out_x,          // Output: count * 4 uint64s  
    uint64_t *out_y,          // Output: count * 4 uint64s
    int *out_valid,           // Output: count ints
    int count
) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= count) return;
    
    // Load scalar
    uint64_t k[4];
    for (int i = 0; i < 4; i++) k[i] = scalars[idx * 4 + i];
    
    // Check zero
    if ((k[0] | k[1] | k[2] | k[3]) == 0) {
        out_valid[idx] = 0;
        return;
    }
    
    // Scalar mult using precomputed G table
    uint64_t rx[4], ry[4];
    int r_inf = 1;
    
    for (int bit = 0; bit < 256; bit++) {
        if ((k[bit/64] >> (bit % 64)) & 1) {
            ec_add(rx, ry, &r_inf, rx, ry, r_inf, GTX[bit], GTY[bit], 0);
        }
    }
    
    // Store result
    for (int i = 0; i < 4; i++) {
        out_x[idx * 4 + i] = rx[i];
        out_y[idx * 4 + i] = ry[i];
    }
    out_valid[idx] = r_inf ? 0 : 1;
}

// ============================================================
// HOST API
// ============================================================

extern "C" {

__declspec(dllexport) int cuda_init(uint64_t *gtx, uint64_t *gty) {
    cudaError_t err;
    err = cudaMemcpyToSymbol(GTX, gtx, 256 * 4 * sizeof(uint64_t));
    if (err != cudaSuccess) return -1;
    err = cudaMemcpyToSymbol(GTY, gty, 256 * 4 * sizeof(uint64_t));
    if (err != cudaSuccess) return -2;
    return 0;
}

__declspec(dllexport) int cuda_batch_mult(
    uint64_t *scalars, uint64_t *out_x, uint64_t *out_y, int *out_valid, int count
) {
    uint64_t *d_scalars, *d_out_x, *d_out_y;
    int *d_valid;
    
    cudaMalloc(&d_scalars, count * 4 * sizeof(uint64_t));
    cudaMalloc(&d_out_x, count * 4 * sizeof(uint64_t));
    cudaMalloc(&d_out_y, count * 4 * sizeof(uint64_t));
    cudaMalloc(&d_valid, count * sizeof(int));
    
    cudaMemcpy(d_scalars, scalars, count * 4 * sizeof(uint64_t), cudaMemcpyHostToDevice);
    
    int threads = 256;
    int blocks = (count + threads - 1) / threads;
    kernel_batch_mult<<<blocks, threads>>>(d_scalars, d_out_x, d_out_y, d_valid, count);
    
    cudaMemcpy(out_x, d_out_x, count * 4 * sizeof(uint64_t), cudaMemcpyDeviceToHost);
    cudaMemcpy(out_y, d_out_y, count * 4 * sizeof(uint64_t), cudaMemcpyDeviceToHost);
    cudaMemcpy(out_valid, d_valid, count * sizeof(int), cudaMemcpyDeviceToHost);
    
    cudaFree(d_scalars);
    cudaFree(d_out_x);
    cudaFree(d_out_y);
    cudaFree(d_valid);
    
    return 0;
}

__declspec(dllexport) int cuda_get_device_info(char *name, int *cores, size_t *mem) {
    cudaDeviceProp prop;
    if (cudaGetDeviceProperties(&prop, 0) != cudaSuccess) return -1;
    strcpy(name, prop.name);
    *cores = prop.multiProcessorCount * 128;  // Approximate
    *mem = prop.totalGlobalMem;
    return 0;
}

}
