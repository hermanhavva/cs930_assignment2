"""Statistical and mask-reuse attacks on the educational model."""

import numpy as np

from toy_dsa.model import Signature


def signed_responses(signatures: list[Signature]) -> np.ndarray:
    if not signatures:
        raise ValueError("at least one signature is required")
    return np.stack([sig.challenge * sig.response for sig in signatures])


def estimate_mean(samples: np.ndarray) -> np.ndarray:
    if samples.ndim != 2 or samples.shape[0] == 0:
        raise ValueError("samples must be a nonempty two-dimensional array")
    return np.rint(samples.mean(axis=0)).astype(np.int64)


def estimate_midpoint(samples: np.ndarray) -> np.ndarray:
    if samples.ndim != 2 or samples.shape[0] == 0:
        raise ValueError("samples must be a nonempty two-dimensional array")
    return np.rint((samples.max(axis=0) + samples.min(axis=0)) / 2).astype(np.int64)


def recover_reused_mask(first: Signature, second: Signature) -> np.ndarray:
    if first.challenge == second.challenge:
        raise ValueError("challenges must differ")
    if first.response.shape != second.response.shape:
        raise ValueError("response dimensions differ")
    numerator = first.response - second.response
    denominator = first.challenge - second.challenge
    if np.any(numerator % denominator):
        raise ValueError("responses are inconsistent with an integer secret")
    return numerator // denominator
