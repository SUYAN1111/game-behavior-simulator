"""Streaming paired exports and transactional, immutable batch publication."""
import csv
import hashlib
import json
import os
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from .config import ROOT, canonical, load_config, verify_sources
from .profiles import initialize
from .rules import EVENT_FIELDS, FORMAT
from .simulation import Simulator, build_slots
from .activities import activity_registry


def write_json(path, value):
    """Write inspectable UTF-8 JSON, rejecting invalid floating point values."""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


class PairedWriter:
    """Write CSV and JSONL from one semantic record, closing both on failure."""

    def __init__(self, csv_path, jsonl_path, fields):
        self.csv_file = csv_path.open('w', encoding='utf-8', newline='')
        try:
            self.jsonl_file = jsonl_path.open('w', encoding='utf-8', newline='')
        except BaseException:
            self.csv_file.close()
            raise
        self.writer = csv.DictWriter(self.csv_file, fieldnames=fields)
        self.writer.writeheader()
        self.count = 0
        self.normalized_hash = hashlib.sha256()

    def write(self, record):
        """Append one record to both formats, encoding details as a JSON object."""
        csv_record = {key: json.dumps(value, ensure_ascii=False, separators=(',', ':'))
                      if isinstance(value, (dict, list)) else value for key, value in record.items()}
        self.writer.writerow(csv_record)
        self.jsonl_file.write(json.dumps(record, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n')
        self.normalized_hash.update(canonical(record) + b'\n')
        self.count += 1

    def close(self):
        """Flush and close both streams, including when a write failed."""
        try:
            self.csv_file.close()
        finally:
            self.jsonl_file.close()


def file_hash(path):
    """Hash large files in bounded memory."""
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def generate(roles, seed, cohort_start, batch_id, output='outputs'):
    """Generate, reread, validate and atomically publish a new isolated batch.

    Existing successful and failed batch IDs are protected. Interrupted staging
    data and failure.json remain inspectable. Retry with a new ID.
    """
    from .validation import validate
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,99}', batch_id):
        raise ValueError('Invalid batch ID')
    configs = load_config()
    start = datetime.strptime(cohort_start, '%Y-%m-%d')
    cutoff = start + timedelta(days=14)
    root = Path(output)
    root.mkdir(parents=True, exist_ok=True)
    final = root / batch_id
    staging = root / ('.' + batch_id + '.staging')
    if final.exists():
        raise FileExistsError(f'Batch already exists: {final}')
    staging.mkdir()  # Exclusive creation protects simultaneous same-ID attempts.
    began = time.perf_counter()
    try:
        profiles, cohorts = initialize(roles, seed, batch_id, configs)
        slots = build_slots(start, cutoff, configs)
        for module, value in configs.items():
            path = staging / 'scenario_configs' / module
            path.parent.mkdir(parents=True, exist_ok=True)
            write_json(path, value)
        slot_rows = [dict(batch_id=batch_id, party_slot_id=slot['party_slot_id'],
            scheduled_start_at=slot['start'].strftime(FORMAT), scheduled_end_at=slot['end'].strftime(FORMAT),
            duration_seconds=int((slot['end']-slot['start']).total_seconds()), schedule_version='T04-V1.2') for slot in slots]
        instance_rows = [dict(batch_id=batch_id, party_instance_id=slot['party_instance_id'],
            party_slot_id=slot['party_slot_id'], scheduled_start_at=slot['start'].strftime(FORMAT),
            scheduled_end_at=slot['end'].strftime(FORMAT), theme_id=None) for slot in slots]
        write_json(staging / 'party_slots.json', slot_rows)
        write_json(staging / 'party_instance_registry.json', instance_rows)
        write_json(staging / 'activity_registry.json', activity_registry(configs))
        profile_writer = PairedWriter(staging / 'role_profiles.csv', staging / 'role_profiles.jsonl', list(profiles[0]))
        try:
            for profile in profiles:
                profile_writer.write(profile)
        finally:
            profile_writer.close()
        events = PairedWriter(staging / 'raw_events.csv', staging / 'events.jsonl', EVENT_FIELDS)
        try:
            for profile, cohort in zip(profiles, cohorts):
                Simulator(profile, seed, configs, slots, events.write).run(start + timedelta(days=cohort), cutoff)
        finally:
            events.close()
        source_hashes = verify_sources()
        code_files = sorted((ROOT / 'game_behavior_simulator').glob('*.py'))
        code_version = hashlib.sha256(b''.join(path.name.encode() + path.read_bytes() for path in code_files)).hexdigest()
        manifest = dict(batch_id=batch_id, scenario_id='xinghui_t01_t05', rule_version='T01-T05-current',
            generator_version='0.1.0', batch_config_version='baseline-1.0', experiment_version='baseline-1.0',
            random_implementation_version='numpy-PCG64-sha256-v1', seed=seed, timezone='Asia/Shanghai',
            observation_cutoff_at=cutoff.strftime(FORMAT), processing_cutoff_at=cutoff.strftime(FORMAT),
            spec_versions=source_hashes, normalized_config_sha256=hashlib.sha256(canonical(configs)).hexdigest(),
            code_version=code_version)
        write_json(staging / 'manifest.json', manifest)
        normalized_inputs = dict(role_profiles=hashlib.sha256(canonical(profiles)).hexdigest(),
            scenario_configs=manifest['normalized_config_sha256'],
            party_slots=hashlib.sha256(canonical(slot_rows)).hexdigest(),
            party_instance_registry=hashlib.sha256(canonical(instance_rows)).hexdigest())
        write_json(staging / 'input_summary.json', dict(roles=roles, seed=seed, cohort_start=cohort_start,
            batch_id=batch_id, formal_batch=roles >= 10000, numpy_version=__import__('numpy').__version__,
            normalized_input_sha256=normalized_inputs,
            combined_inputs_sha256=hashlib.sha256(canonical(normalized_inputs)).hexdigest(),
            source_events_sha256=events.normalized_hash.hexdigest()))
        integrity = {path.relative_to(staging).as_posix(): file_hash(path)
                     for path in staging.rglob('*') if path.is_file()}
        write_json(staging / 'integrity.json', integrity)
        report = validate(staging, formal=roles >= 10000)
        report['generation_and_validation_seconds'] = round(time.perf_counter() - began, 3)
        write_json(staging / 'generation_report.json', report)
        if final.exists():
            raise FileExistsError(f'Batch appeared during generation: {final}')
        os.rename(staging, final)
        return dict(path=str(final.resolve()), **report)
    except BaseException as error:
        write_json(staging / 'failure.json', dict(error_type=type(error).__name__, error=str(error),
                                                 retry='Use a fresh batch ID after correcting the failure'))
        raise
