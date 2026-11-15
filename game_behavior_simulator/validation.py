"""Independent disk reread, semantic comparison, replay and behavior coverage."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from itertools import zip_longest
from pathlib import Path
from .config import canonical, load_config, verify_sources
from .profiles import initialize
from .rules import RoleState, EVENT_FIELDS, FORMAT, require
from .simulation import build_slots
from .storage import file_hash
from .activities import activity_registry


def read_pairs(csv_path, jsonl_path, fields):
    """Stream CSV and JSONL together, comparing their restored logical records."""
    with csv_path.open(encoding='utf-8', newline='') as csv_file, jsonl_path.open(encoding='utf-8') as jsonl:
        reader = csv.DictReader(csv_file)
        require(reader.fieldnames == fields, f'CSV header mismatch: {csv_path}')
        for index, (row, line) in enumerate(zip_longest(reader, jsonl), 1):
            require(row is not None and line is not None, f'CSV/JSONL row count differs at {index}')
            record = json.loads(line)
            require(list(record) == fields, f'JSONL fields differ at row {index}')
            for key, value in record.items():
                raw = row[key]
                if isinstance(value, (int, float, bool, dict, list)):
                    restored = json.loads(raw)
                else:
                    restored = raw
                require(type(restored) is type(value) and restored == value, f'CSV/JSONL differs at {index}/{key}')
            yield record


def validate(directory, formal=False):
    """Reread an existing batch and reject integrity, identity or scenario failures.

    Formal validation additionally requires 10,000 roles and all eight coverage
    thresholds. No generation-time objects or reports are trusted.
    """
    directory = Path(directory)
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    required_manifest = ['batch_id', 'scenario_id', 'rule_version', 'generator_version', 'batch_config_version',
        'experiment_version', 'random_implementation_version', 'seed', 'timezone', 'observation_cutoff_at',
        'processing_cutoff_at', 'spec_versions', 'normalized_config_sha256', 'code_version']
    require(set(manifest) == set(required_manifest), 'Manifest fields differ from contract')
    require(manifest['spec_versions'] == verify_sources(), 'Source versions mismatch')
    require(manifest['timezone'] == 'Asia/Shanghai', 'Invalid timezone')
    configs = load_config(directory / 'scenario_configs')
    require(hashlib.sha256(canonical(configs)).hexdigest() == manifest['normalized_config_sha256'], 'Configuration digest mismatch')
    integrity = json.loads((directory / 'integrity.json').read_text(encoding='utf-8'))
    required_files = {'manifest.json', 'input_summary.json', 'role_profiles.csv', 'role_profiles.jsonl',
                      'raw_events.csv', 'events.jsonl', 'party_slots.json', 'party_instance_registry.json', 'activity_registry.json'}
    required_files.update('scenario_configs/' + key for key in configs)
    require(set(integrity) == required_files, 'Incomplete integrity inventory')
    for filename, digest in integrity.items():
        require(file_hash(directory / filename) == digest, f'File hash mismatch: {filename}')
    inputs = json.loads((directory / 'input_summary.json').read_text(encoding='utf-8'))
    count, seed, batch_id = inputs['roles'], manifest['seed'], manifest['batch_id']
    formal = formal or count >= 10000
    require(json.loads((directory / 'activity_registry.json').read_text(encoding='utf-8')) == activity_registry(configs), 'Activity registry mismatch')
    require(inputs['seed'] == seed and inputs['batch_id'] == batch_id, 'Input/manifest mismatch')
    start = datetime.strptime(inputs['cohort_start'], '%Y-%m-%d')
    cutoff = datetime.strptime(manifest['observation_cutoff_at'], FORMAT)
    require(cutoff == start + timedelta(days=14), 'Incomplete D7 observation range')
    expected, cohorts = initialize(count, seed, batch_id, configs)
    fields = list(expected[0])
    profiles = list(read_pairs(directory / 'role_profiles.csv', directory / 'role_profiles.jsonl', fields))
    require(profiles == expected, 'Profiles differ from approved deterministic initialization')
    require(len(profiles) == count and (not formal or count >= 10000), 'Insufficient role count')
    slots = build_slots(start, cutoff, configs)
    slot_rows = json.loads((directory / 'party_slots.json').read_text(encoding='utf-8'))
    instance_rows = json.loads((directory / 'party_instance_registry.json').read_text(encoding='utf-8'))
    require(len(slot_rows) == len(slots) == len(instance_rows), 'Party registry size mismatch')
    normalized_inputs = dict(role_profiles=hashlib.sha256(canonical(profiles)).hexdigest(),
        scenario_configs=manifest['normalized_config_sha256'],
        party_slots=hashlib.sha256(canonical(slot_rows)).hexdigest(),
        party_instance_registry=hashlib.sha256(canonical(instance_rows)).hexdigest())
    require(inputs['normalized_input_sha256'] == normalized_inputs and
        inputs['combined_inputs_sha256'] == hashlib.sha256(canonical(normalized_inputs)).hexdigest(), 'Normalized input digest mismatch')
    for slot, row, instance in zip(slots, slot_rows, instance_rows):
        require(set(row) == {'batch_id','party_slot_id','scheduled_start_at','scheduled_end_at','duration_seconds','schedule_version'}, 'Slot schema')
        require(set(instance) == {'batch_id','party_instance_id','party_slot_id','scheduled_start_at','scheduled_end_at','theme_id'}, 'Instance schema')
        require(row['batch_id'] == instance['batch_id'] == batch_id and
            row['party_slot_id'] == instance['party_slot_id'] == slot['party_slot_id'] and
            row['scheduled_start_at'] == instance['scheduled_start_at'] == slot['start'].strftime(FORMAT) and
            row['scheduled_end_at'] == instance['scheduled_end_at'] == slot['end'].strftime(FORMAT) and
            instance['party_instance_id'] == slot['party_instance_id'] and instance['theme_id'] is None and
            row['duration_seconds'] == 900, 'Party registry content mismatch')
    states = {profile['role_id']: RoleState(profile, seed, configs, slots) for profile in profiles}
    coverage = Counter()
    event_types = Counter()
    start_dates = {}
    cross_day = set()
    exploration = set()
    sessions = Counter()
    events = 0
    event_ids = set()
    normalized_events = hashlib.sha256()
    diagnostics = {persona: dict(roles=0, event_counts=Counter(), login_day_roles=defaultdict(set),
                                 task_start_counts=Counter(), task_complete_counts=Counter())
                   for persona in configs['07-03/section-12.1.json']['persona_mix']}
    for event in read_pairs(directory / 'raw_events.csv', directory / 'events.jsonl', EVENT_FIELDS):
        role = event['role_id']
        require(role in states, f'Unknown role {role}')
        state = states[role]
        require(event['event_id'] not in event_ids, 'Duplicate event identity')
        event_ids.add(event['event_id'])
        normalized_events.update(canonical(event) + b'\n')
        try:
            state.apply(event)
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(f'{event["event_id"]}: {error}') from error
        require(event['ts'] < manifest['observation_cutoff_at'], 'Event beyond observation cutoff')
        require(event['ingested_at'] < manifest['processing_cutoff_at'], 'Event beyond receipt cutoff')
        name, details = event['event_name'], event['details']
        diagnostic = diagnostics[state.profile['persona_id']]
        diagnostic['event_counts'][name] += 1
        events += 1
        event_types[name] += 1
        if name == 'LoginRole':
            sessions[role] += 1
            relative_day = (datetime.strptime(event['ts'], FORMAT).date() - state.first_login.date()).days
            diagnostic['login_day_roles'][relative_day].add(role)
        if name == 'TaskStart':
            diagnostic['task_start_counts'][details['task_id']] += 1
            start_dates[(role, details['task_id'])] = event['ts'][:10]
            if details['task_id'] in ('T04', 'T05'):
                coverage[details['task_id'].lower() + '_started_roles'] += 1
        if name == 'TaskComplete' and start_dates[(role, details['task_id'])] < event['ts'][:10]:
            cross_day.add(role)
        if name == 'TaskComplete':
            diagnostic['task_complete_counts'][details['task_id']] += 1
        if name == 'ActionPerformed':
            if details['action_id'] == 'use_acceleration':
                coverage['boosted_crop_cycles'] += 1
            if details['action_id'] == 'fishing_attempt' and details['task_id'] is None:
                exploration.add(role)
        if name == 'HarvestResult' and not details['boost_used']:
            coverage['nonboosted_harvest_cycles'] += 1
        if name == 'PartyMatchEnd':
            coverage['party_completions' if details['end_reason'] == 'completed' else 'party_early_leaves'] += 1
    require(inputs['source_events_sha256'] == normalized_events.hexdigest(), 'Normalized event digest mismatch')
    for profile, cohort in zip(profiles, cohorts):
        state = states[profile['role_id']]
        require(state.first_login is not None and state.first_login.date() == (start + timedelta(days=cohort)).date(), 'First login/cohort mismatch')
        diagnostics[profile['persona_id']]['roles'] += 1
    coverage['cross_day_task_completions'] = len(cross_day)
    coverage['optional_exploration_roles'] = len(exploration)
    thresholds = dict(t04_started_roles=100, t05_started_roles=100, boosted_crop_cycles=30,
        nonboosted_harvest_cycles=30, party_early_leaves=30, party_completions=30,
        cross_day_task_completions=30, optional_exploration_roles=30)
    missing = {key: dict(actual=coverage[key], required=value) for key, value in thresholds.items() if coverage[key] < value}
    require(not formal or not missing, f'Formal behavior coverage failed: {missing}')
    means = {}
    for persona, centers in configs['07-03/section-12.1.json']['trait_sampling']['means'].items():
        selected = [profile for profile in profiles if profile['persona_id'] == persona]
        means[persona] = {trait: sum(profile[trait] for profile in selected)/len(selected) for trait in centers} if selected else {}
        if count >= 2000:
            require(all(abs(means[persona][trait]-mean) <= .03 for trait, mean in centers.items()), 'Trait mean tolerance exceeded')
    for diagnostic in diagnostics.values():
        diagnostic['login_day_roles'] = {f'D{day}': len(roles) for day, roles in sorted(diagnostic['login_day_roles'].items())}
    path_counts = Counter(f'completed_{state.task_index-1}_stages' for state in states.values())
    return dict(status='passed', formal=formal, roles=count, events=events, event_types=dict(event_types),
        source_extract_complete=True, source_events_sha256=normalized_events.hexdigest(),
        persona_counts=dict(Counter(profile['persona_id'] for profile in profiles)), trait_means=means,
        coverage=dict(coverage), coverage_shortfalls=missing, repeated_login_roles=sum(value > 1 for value in sessions.values()),
        persona_diagnostics=diagnostics, path_counts=dict(path_counts))
