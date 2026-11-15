"""Windows-friendly generate and independent validate command entry points."""
import argparse
import json
from pathlib import Path
from .storage import generate
from .validation import validate


def main():
    """Parse CLI arguments, execute the requested operation, and fail explicitly."""
    parser = argparse.ArgumentParser(prog='game_behavior_simulator')
    subparsers = parser.add_subparsers(dest='command', required=True)
    generation = subparsers.add_parser('generate')
    generation.add_argument('--roles', type=int, required=True)
    generation.add_argument('--seed', type=int, required=True)
    generation.add_argument('--cohort-start', required=True)
    generation.add_argument('--batch-id', required=True)
    generation.add_argument('--output', default='outputs')
    validation = subparsers.add_parser('validate')
    validation.add_argument('--batch-id', required=True)
    validation.add_argument('--output', default='outputs')
    validation.add_argument('--formal', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'generate':
            result = generate(args.roles, args.seed, args.cohort_start, args.batch_id, args.output)
        else:
            result = validate(Path(args.output) / args.batch_id, args.formal)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, f'{type(error).__name__}: {error}\n')


if __name__ == '__main__':
    main()
