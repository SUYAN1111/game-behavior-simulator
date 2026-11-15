"""Reconstruct the approved modular JSON from contract section 3.2.

Run from the repository root. Source documents are read only.
"""
import json
import re
from pathlib import Path


def extract():
    """Write all 382 typed leaves, preserving module and array order."""
    source = next(p for p in Path('docs/source').rglob('*.md') if p.stat().st_size > 600000)
    modules = {}
    count = 0
    for line in source.read_text(encoding='utf-8').splitlines():
        cells = [part.strip() for part in line.split('|')[1:-1]]
        if len(cells) != 9 or not cells[1].startswith('scenario_configs/'):
            continue
        _, filename, local_path, raw_value, *_ = cells
        tokens = re.findall(r'[^.\[\]]+', local_path)
        node = modules.setdefault(filename, {})
        for index, token in enumerate(tokens):
            key = int(token) if isinstance(node, list) else token
            if isinstance(node, list):
                while len(node) <= key:
                    node.append(None)
            value = json.loads(raw_value)
            if index == len(tokens) - 1:
                node[key] = value
            else:
                container = [] if tokens[index + 1].isdigit() else {}
                if isinstance(node, list):
                    if node[key] is None:
                        node[key] = container
                elif key not in node:
                    node[key] = container
                node = node[key]
        count += 1
    if count != 382:
        raise ValueError(f'Expected 382 source leaves, got {count}')
    for filename, module in modules.items():
        path = Path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(module, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Extracted {count} leaves in {len(modules)} modules')


if __name__ == '__main__':
    extract()
