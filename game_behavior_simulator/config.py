"""Approved configuration loading and CV00–CV10 baseline validation.

The contract catalogue is the authority for structure, types and baseline values.
No Variant overrides are authorized in this implementation.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def canonical(value):
    """Return stable UTF-8 JSON bytes, rejecting non-finite numbers."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('utf-8')


def verify_sources():
    """Check all 16 locked source hashes before using their business definitions.

    Raises ValueError when the source set or any byte digest differs.
    """
    manifest = (ROOT / 'docs/SOURCE_MANIFEST.md').read_text(encoding='utf-8')
    sources = list((ROOT / 'docs/source').rglob('*.md'))
    if len(sources) != 16:
        raise ValueError('Expected exactly 16 approved source files')
    hashes = {}
    for path in sources:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest not in manifest:
            raise ValueError(f'Source hash mismatch: {path}')
        hashes[path.name] = digest
    return hashes


def load_config(directory=None):
    """Load modular baseline JSON and enforce the 382-leaf authorized contract.

    Equality to the approved typed baseline also enforces its CV01–CV09
    categorical and relational constraints. CV10 rejects every unapproved change.
    Returns a module-path keyed mapping. Raises ValueError on invalid input.
    """
    verify_sources()
    directory = Path(directory or ROOT / 'scenario_configs')
    contract = next(p for p in (ROOT / 'docs/source').rglob('*.md')
                    if p.stat().st_size > 600000)
    expected = {}
    for line in contract.read_text(encoding='utf-8').splitlines():
        cells = [part.strip() for part in line.split('|')[1:-1]]
        if len(cells) == 9 and cells[1].startswith('scenario_configs/'):
            expected[(cells[1].removeprefix('scenario_configs/'), cells[2])] = json.loads(cells[3])
    modules = {p.relative_to(directory).as_posix(): json.loads(p.read_text(encoding='utf-8'))
               for p in directory.rglob('*.json')}
    if set(modules) != {module for module, _ in expected}:
        raise ValueError('CV00 missing or unknown configuration module')
    actual = {}

    def visit(module, value, local=''):
        if isinstance(value, dict):
            for key, child in value.items():
                visit(module, child, f'{local}.{key}' if local else key)
        elif isinstance(value, list) and (module, local) not in expected:
            for index, child in enumerate(value):
                visit(module, child, f'{local}[{index}]')
        else:
            actual[(module, local)] = value

    for module, value in modules.items():
        visit(module, value)
    if set(actual) != set(expected) or len(expected) != 382:
        raise ValueError(f'CV00 configuration path mismatch: missing={set(expected)-set(actual)}, '
                         f'unknown={set(actual)-set(expected)}')
    for key, baseline in expected.items():
        if type(actual[key]) is not type(baseline) or canonical(actual[key]) != canonical(baseline):
            raise ValueError(f'CV00/CV10 unauthorized value or type at {key}')
    return modules
