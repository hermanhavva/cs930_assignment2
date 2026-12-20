import numpy as np
import pytest

from toy_dsa.model import (
    Parameters,
    Signature,
    challenge,
    generate_key,
    sign,
    sign_with_mask,
    verify,
)


def test_key_and_signature_equations() -> None:
    params = Parameters()
    rng = np.random.default_rng(7)
    key = generate_key(params, rng)
    assert np.array_equal(key.public, key.matrix @ key.secret % params.q)
    for rejection in (False, True):
        for i in range(50):
            message = f"message-{i}".encode()
            signature, attempts = sign(key, message, rng, params, rejection=rejection)
            assert attempts >= 1
            assert verify(key.matrix, key.public, message, signature, params, rejection=rejection)
            commitment = (
                key.matrix @ signature.response - signature.challenge * key.public
            ) % params.q
            altered_message = next(
                f"other-{j}".encode()
                for j in range(20)
                if challenge(commitment, f"other-{j}".encode(), params) != signature.challenge
            )
            assert not verify(
                key.matrix, key.public, altered_message, signature, params, rejection=rejection
            )
            if rejection:
                assert np.max(abs(signature.response)) <= params.accepted_bound


def test_tampered_signature_and_invalid_shape() -> None:
    params = Parameters()
    rng = np.random.default_rng(8)
    key = generate_key(params, rng)
    signature, _ = sign(key, b"test", rng, params, rejection=True)
    altered = Signature(signature.challenge, signature.response + params.q)
    assert not verify(key.matrix, key.public, b"test", altered, params, rejection=True)
    assert not verify(
        key.matrix, key.public, b"test", Signature(0, signature.response), params, rejection=True
    )
    assert not verify(
        key.matrix, key.public, b"test", Signature(1, np.zeros(2)), params, rejection=True
    )


def test_challenge_and_mask_validation() -> None:
    params = Parameters()
    rng = np.random.default_rng(9)
    key = generate_key(params, rng)
    mask = np.zeros(params.n, dtype=np.int64)
    first = sign_with_mask(key, b"same", mask, params)
    assert first.challenge == sign_with_mask(key, b"same", mask, params).challenge
    assert challenge(key.matrix @ mask % params.q, b"same", params) in (-1, 1)
    with pytest.raises(ValueError):
        sign_with_mask(key, b"same", np.full(params.n, 21), params)
    with pytest.raises(ValueError):
        challenge(np.zeros(params.n), b"same", params)
    with pytest.raises(ValueError):
        Parameters(mask_bound=3, secret_bound=3)
