"""Generic PCG64 streams and stable probability computations (07-03 §§6,14)."""
import hashlib
import json
import math
from decimal import Decimal
import numpy as np


def make_rng(seed: int, role_id: int, stream: str, decision_key: str):
    """Derive one isolated semantic opportunity stream with SHA-256/PCG64."""
    payload = json.dumps([seed, role_id, stream, decision_key],
                         separators=(',', ':'), ensure_ascii=True).encode('utf-8')
    derived = int.from_bytes(hashlib.sha256(payload).digest()[:16], 'big')
    return np.random.Generator(np.random.PCG64(derived))


def logistic(value: float) -> float:
    """Compute sigmoid without overflowing at extreme finite utilities."""
    if value >= 0:
        return 1 / (1 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1 + exp_value)


def utility(model, traits, context):
    """Evaluate centered trait and uncentered context utility, requiring inputs."""
    base = model['intercept'] if 'intercept' in model else model['base_score']
    return (base + sum(weight * (traits[key] - .5)
                       for key, weight in model['trait_weights'].items())
            + sum(weight * context[key] for key, weight in model['context_weights'].items()))


def softmax(scores, temperature):
    """Normalize only eligible candidates. Reject empty or invalid inputs."""
    if not scores or temperature <= 0 or not math.isfinite(temperature):
        raise ValueError('Softmax needs candidates and positive finite temperature')
    values = np.array(list(scores.values()), dtype=float) / temperature
    if not np.isfinite(values).all():
        raise ValueError('Non-finite utility')
    weights = np.exp(values - values.max())
    return dict(zip(scores, (weights / weights.sum()).tolist()))


def allocate(count, weights):
    """Allocate exact counts by largest remainder, ties in declared key order."""
    if type(count) is not int or count <= 0:
        raise ValueError('Role count must be a positive integer')
    exact = [Decimal(str(weight)) * count for weight in weights.values()]
    counts = [int(value) for value in exact]
    order = sorted(range(len(exact)), key=lambda i: -(exact[i] - counts[i]))
    for index in order[:count - sum(counts)]:
        counts[index] += 1
    return dict(zip(weights, counts))


def triangular(spec, rng, suffix=''):
    """Sample a configured triangular duration, rounding upward to seconds."""
    return math.ceil(rng.triangular(spec['min' + suffix], spec['mode' + suffix],
                                    spec['max' + suffix]))
