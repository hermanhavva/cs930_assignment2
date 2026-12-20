"""The integer-vector model specified in CS930 Task 2, Scenario 2.1."""

from dataclasses import dataclass
from hashlib import sha256

import numpy as np


@dataclass(frozen=True)
class Parameters:
    n: int = 8
    m: int = 16
    q: int = 1009
    mask_bound: int = 20
    secret_bound: int = 3

    def __post_init__(self) -> None:
        if min(self.n, self.m, self.mask_bound, self.secret_bound) <= 0:
            raise ValueError("dimensions and bounds must be positive")
        if self.q < 3 or self.q > 65535:
            raise ValueError("q must fit in the two-byte hash encoding")
        if self.mask_bound <= self.secret_bound:
            raise ValueError("mask bound must exceed secret bound")

    @property
    def accepted_bound(self) -> int:
        return self.mask_bound - self.secret_bound

    @property
    def theoretical_acceptance(self) -> float:
        return ((2 * self.accepted_bound + 1) / (2 * self.mask_bound + 1)) ** self.n


@dataclass(frozen=True)
class KeyPair:
    matrix: np.ndarray
    secret: np.ndarray
    public: np.ndarray


@dataclass(frozen=True)
class Signature:
    challenge: int
    response: np.ndarray


def generate_key(params: Parameters, rng: np.random.Generator) -> KeyPair:
    matrix = rng.integers(0, params.q, size=(params.m, params.n), dtype=np.int64)
    secret = rng.integers(
        -params.secret_bound, params.secret_bound + 1, size=params.n, dtype=np.int64
    )
    public = matrix @ secret % params.q
    return KeyPair(matrix, secret, public)


def challenge(commitment: np.ndarray, message: bytes, params: Parameters) -> int:
    if commitment.shape != (params.m,):
        raise ValueError("commitment has wrong dimension")
    if not isinstance(message, bytes):
        raise TypeError("message must be bytes")
    encoded = np.asarray(commitment % params.q, dtype="<u2").tobytes()
    payload = b"CS930-toy-DSA-v1" + len(message).to_bytes(8, "little") + message + encoded
    return 1 if sha256(payload).digest()[0] & 1 else -1


def sign_with_mask(
    key: KeyPair, message: bytes, mask: np.ndarray, params: Parameters
) -> Signature:
    if mask.shape != (params.n,) or np.any(abs(mask) > params.mask_bound):
        raise ValueError("mask is outside the permitted range")
    commitment = key.matrix @ mask % params.q
    c = challenge(commitment, message, params)
    return Signature(c, mask + c * key.secret)


def sign(
    key: KeyPair,
    message: bytes,
    rng: np.random.Generator,
    params: Parameters,
    *,
    rejection: bool,
) -> tuple[Signature, int]:
    attempts = 0
    while True:
        attempts += 1
        mask = rng.integers(
            -params.mask_bound, params.mask_bound + 1, size=params.n, dtype=np.int64
        )
        signature = sign_with_mask(key, message, mask, params)
        if not rejection or np.max(abs(signature.response)) <= params.accepted_bound:
            return signature, attempts


def verify(
    matrix: np.ndarray,
    public: np.ndarray,
    message: bytes,
    signature: Signature,
    params: Parameters,
    *,
    rejection: bool,
) -> bool:
    if matrix.shape != (params.m, params.n) or public.shape != (params.m,):
        return False
    if signature.response.shape != (params.n,) or signature.challenge not in (-1, 1):
        return False
    bound = params.accepted_bound if rejection else params.mask_bound + params.secret_bound
    if np.max(abs(signature.response)) > bound:
        return False
    recovered = (matrix @ signature.response - signature.challenge * public) % params.q
    return challenge(recovered, message, params) == signature.challenge
