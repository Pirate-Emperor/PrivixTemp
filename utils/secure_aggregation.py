"""
Author: Rahul Kumar Singh
Version: v1.0 – October 2025
License: All Rights Reserved – No Use Permitted

Copyright (c) 2025 Rahul Kumar Singh. All rights reserved.
Any use of this code for research, education, commercial, or other purposes is strictly prohibited without explicit written permission from the author.

Disclaimer:
This code is strictly private and confidential.
It is not intended for experimentation, production, or any form of deployment.
Unauthorized copying, modification, or distribution is prohibited.
"""

import random

M = 2**61 - 1  # large modulus for masking

def generate_pairwise_masks(n_clients, vector_len=1):
    r = [[None]*n_clients for _ in range(n_clients)]
    for i in range(n_clients):
        for j in range(n_clients):
            if i == j:
                r[i][j] = [0]*vector_len if vector_len > 1 else 0
            else:
                if vector_len == 1:
                    r[i][j] = random.randrange(M)
                else:
                    r[i][j] = [random.randrange(M) for _ in range(vector_len)]
    return r

def compute_client_mask(i, r):
    n = len(r)
    first_val = r[i][0]
    if isinstance(first_val, int):
        mask = sum(r[i][j] - r[j][i] for j in range(n)) % M
        return mask
    elif isinstance(first_val, list):
        vector_len = len(first_val)
        mask = [0]*vector_len
        for k in range(vector_len):
            for j in range(n):
                mask[k] = (mask[k] + r[i][j][k] - r[j][i][k]) % M
        return mask


def apply_mask(value, mask):
    if isinstance(value, int):
        return (value + mask) % M
    elif isinstance(value, list):
        if isinstance(mask, int):
            return [(v + mask) % M for v in value]
        elif isinstance(mask, list):
            if len(mask) != len(value):
                raise ValueError("Mask and value must have the same length")
            return [(v + m) % M for v, m in zip(value, mask)]
        else:
            raise ValueError(f"Unsupported mask type: {type(mask)}")
    else:
        raise ValueError(f"Unsupported value type: {type(value)}")

def unwrap_mod(x, M):
    # to convert from modulo space to integer
    if x > M // 2:
        return x - M
    return x

def aggregate_masked(masked_values):
    if not masked_values:
        return 0
    first_val = masked_values[0]
    if isinstance(first_val, int):
        return unwrap_mod(sum(masked_values) % M, M)
    elif isinstance(first_val, list):
        n = len(first_val)
        agg = [0]*n
        for val in masked_values:
            for i in range(n):
                agg[i] = (agg[i] + val[i]) % M
        agg = [unwrap_mod(x, M) for x in agg]
        return agg
    else:
        raise ValueError(f"Unsupported value type: {type(first_val)}")
