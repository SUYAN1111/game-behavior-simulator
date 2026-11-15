"""Authoritative event replay and scenario rules for 07-02 and 07-04-01–05.

Generation and file validation both use this state transition implementation.
State only changes after event preconditions pass.
"""
import math
from datetime import datetime, timedelta
from .probability import make_rng, triangular
from .profiles import calendar

FORMAT = '%Y-%m-%d %H:%M:%S'
EVENT_FIELDS = ['ts', 'account', 'role_id', 'role_name', 'event_name', 'event_id',
                'session_id', 'event_seq', 'ingested_at', 'details']
DETAIL_FIELDS = {
    'LoginRole': [], 'SessionEnd': [], 'TaskStart': ['task_id'],
    'TaskComplete': ['task_id'],
    'TaskProgress': ['task_id', 'progress_key', 'value_before', 'value_after', 'active_seconds'],
    'ActionPerformed': ['action_id', 'target_type', 'target_id', 'outcome', 'task_id'],
    'PlantResult': ['crop_cycle_id', 'crop_id', 'activity_context', 'task_id', 'active_seconds'],
    'HarvestResult': ['crop_cycle_id', 'boost_used', 'active_seconds'],
    'PartyMatchStart': ['party_instance_id', 'theme_id', 'activity_context', 'task_id'],
    'PartyMatchEnd': ['party_instance_id', 'end_reason'],
}


def require(condition, message):
    """Raise an explicit validation error for a violated invariant."""
    if not condition:
        raise ValueError(message)


def task_config(configs, task):
    """Resolve a task to its authoritative scenario configuration."""
    return configs[f'07-04-{int(task[1:]):02}/task.json']


def fishing_parameters(config, successes, failures, rng):
    """Compute shared tutorial/free-fishing probability and full attempt seconds."""
    probability = config['catch_probability']
    experience = min(successes + failures, probability['experience_count_cap'])
    chance = max(probability['min_probability'], min(probability['max_probability'],
        probability['base'] - probability['success_count_penalty'] * successes
        - probability['failure_count_penalty'] * failures + probability['experience_bonus'] * experience))
    duration = config['attempt_duration_seconds']
    seconds = (duration['base'] + duration['environment_amplitude'] *
               (1 - math.exp(-duration['environment_growth_rate'] * successes))
               + duration['failure_penalty_seconds'] * failures
               - duration['experience_reduction_seconds'] * min(successes + failures, duration['experience_count_cap'])
               + int(rng.integers(duration['noise']['min'], duration['noise']['max'] + 1)))
    return chance, max(1, int(round(seconds)))


class RoleState:
    """Replay one role, retaining persistent task, crop, fishing and party state."""

    def __init__(self, profile, seed, configs, slots):
        self.profile = profile
        self.seed = seed
        self.configs = configs
        self.slots = {slot['party_slot_id']: slot for slot in slots}
        self.instances = {slot['party_instance_id']: slot for slot in slots}
        self.task_index = 1
        self.started = False
        self.progress = {'T01': 0, 'T02': 1, 'T03': 0}
        self.work = 0
        self.successes = 0
        self.failures = 0
        self.tutorial_caught = False
        self.planted = None
        self.crop_id = f'C-{profile["role_id"]}-T05-001'
        self.boosted_at = None
        self.harvested = False
        self.registration = None
        self.party = None
        self.party_completed = False
        self.online = False
        self.session = None
        self.sessions = set()
        self.login_at = None
        self.first_login = None
        self.last_ts = None
        self.last_busy = None
        self.seq = 0
        self.daily_used = {}
        self.session_limit = None

    @property
    def task(self):
        """Current available/in-progress task, or None after completing T05."""
        return f'T{self.task_index:02}' if self.task_index <= 5 else None

    def workload(self):
        """Stable total work for the current T01 facility or T02 level."""
        config = task_config(self.configs, self.task)
        if self.task == 'T01':
            node = config['facilities'][self.progress['T01']]
            key = 'T01/' + node['id']
        else:
            node = config['level_upgrades'][self.progress['T02'] - 1]
            key = f'T02/{node["from_level"]}-{node["to_level"]}'
        return triangular(node['work_seconds'], make_rng(self.seed, self.profile['role_id'], 'task_workload', key))

    def mature_at(self):
        """Derive natural/boosted maturity without creating a player event."""
        if self.planted is None:
            return None
        natural = self.planted + timedelta(seconds=task_config(self.configs, 'T05')['tutorial_crop']['natural_growth_seconds'])
        return min(natural, self.boosted_at) if self.boosted_at else natural

    def can_boost(self, begin, available):
        """Check the entire boost interval, including natural-maturity precedence."""
        config = task_config(self.configs, 'T05')['acceleration']
        seconds = config['active_seconds']
        return (self.task == 'T05' and self.started and self.planted is not None and
                self.boosted_at is None and available >= seconds and
                begin >= self.planted + timedelta(seconds=config['tutorial_prompt_delay_seconds']) and
                begin + timedelta(seconds=seconds) < self.mature_at())

    def apply(self, event):
        """Validate and commit one event. Raise ValueError with event-local context."""
        require(list(event) == EVENT_FIELDS, 'Event must have exactly the ordered ten fields')
        for key in ['role_id', 'event_seq']:
            require(type(event[key]) is int, f'{key} must be integer')
        for key in EVENT_FIELDS:
            if key not in ('role_id', 'event_seq', 'details'):
                require(isinstance(event[key], str) and bool(event[key]), f'{key} must be nonempty string')
        require(event['role_id'] == self.profile['role_id'] and
                event['account'] == self.profile['account'] and event['role_name'] == self.profile['role_name'], 'Role identity mismatch')
        ts = datetime.strptime(event['ts'], FORMAT)
        require(ts.strftime(FORMAT) == event['ts'], 'Noncanonical timestamp')
        require(datetime.strptime(event['ingested_at'], FORMAT) >= ts, 'Receipt before occurrence')
        require(event['event_seq'] == self.seq + 1, 'Noncontinuous event sequence')
        require(self.last_ts is None or ts >= self.last_ts, 'Time moved backward')
        name, details = event['event_name'], event['details']
        require(name in DETAIL_FIELDS and isinstance(details, dict), 'Unknown event or nonobject details')
        required = set(DETAIL_FIELDS[name])
        if name == 'TaskProgress' and details.get('task_id') == 'T03' and details.get('value_before') == 0:
            required.remove('active_seconds')
        allowed = required.copy()
        if name == 'ActionPerformed':
            timing = 'wait_seconds' if details.get('action_id') == 'wait_segment' else 'active_seconds'
            required.add(timing)
            allowed.add(timing)
        require(required <= set(details) <= allowed, f'Invalid {name} details fields')
        seconds = details.get('active_seconds', details.get('wait_seconds', 0))
        require(type(seconds) is int and seconds >= 0, 'Invalid duration')
        if name not in ('LoginRole', 'SessionEnd', 'TaskStart', 'TaskComplete', 'PartyMatchStart', 'PartyMatchEnd') and not (name == 'TaskProgress' and details.get('task_id') == 'T03' and details.get('value_before') == 0):
            require(seconds > 0, 'Operation duration must be positive')
        if name == 'LoginRole':
            require(not self.online and event['session_id'] not in self.sessions, 'Overlapping or reused session')
            windows, _ = calendar(self.profile, ts.date(), self.configs)
            require(any(start <= ts < end for start, end in windows), 'Login outside availability')
            self.online = True
            self.session = event['session_id']
            self.sessions.add(self.session)
            self.login_at = ts
            self.last_busy = ts
            self.first_login = self.first_login or ts
            window_index = next(index for index, (start, end) in enumerate(windows) if start <= ts < end)
            window_end = windows[window_index][1]
            key = f'{ts:%Y-%m-%d}/{window_index}'
            model = self.configs['07-03/section-12.2.json']['session_model']
            planned = math.ceil(make_rng(self.seed, self.profile['role_id'], 'session_duration', key).triangular(
                model['min_minutes'], model['mode_minutes'], model['max_minutes']) * 60 *
                (model['engagement_intercept'] + model['engagement_coefficient'] * self.profile['engagement']))
            _, budget = calendar(self.profile, ts.date(), self.configs)
            self.session_limit = min(window_end, ts + timedelta(seconds=min(planned, budget-self.daily_used.get(ts.date(), 0))))
        else:
            require(self.online and self.session == event['session_id'], 'Event outside active session')
            require(ts <= self.session_limit, 'Planned session duration exceeded')
            require(ts - timedelta(seconds=seconds) >= self.last_busy, 'Overlapping activity intervals')
            windows, budget = calendar(self.profile, self.login_at.date(), self.configs)
            require(ts.date() == self.login_at.date() and any(start <= self.login_at < end and ts <= end for start, end in windows), 'Session outside availability')
            require(self.daily_used.get(ts.date(), 0) + (ts - self.login_at).total_seconds() <= budget, 'Daily budget exceeded')
            if seconds:
                self.last_busy = ts
            self._business(name, details, ts)
            if name == 'SessionEnd':
                require(self.party is None, 'Party must end before session')
                self.online = False
                self.daily_used[ts.date()] = self.daily_used.get(ts.date(), 0) + int((ts - self.login_at).total_seconds())
        self.seq += 1
        self.last_ts = ts

    def _business(self, name, details, ts):
        """Check scenario preconditions and update the authoritative persistent state."""
        task = details.get('task_id')
        require(self.party is None or name in ('PartyMatchEnd',), 'Other event during party participation')
        if name == 'TaskStart':
            require(task == self.task and not self.started, 'Illegal task start')
            self.started = True
        elif name == 'TaskProgress':
            require(task == self.task and self.started and task in self.progress, 'Illegal task progress')
            config = task_config(self.configs, task)
            before = self.progress[task]
            require(details['progress_key'] == config['progress']['key'] and
                    type(details['value_before']) is int and type(details['value_after']) is int and
                    details['value_before'] == before and details['value_after'] == before + 1 and
                    before < config['progress']['target_value'], 'Invalid progress transition')
            if task in ('T01', 'T02'):
                require(self.work + details['active_seconds'] == self.workload(), 'Workload evidence mismatch')
                self.work = 0
            else:
                require(before > 0 or self.tutorial_caught, 'Catch evidence missing')
                if before > 0:
                    spec = config['steps'][before]['duration_seconds']
                    expected = triangular(spec, make_rng(self.seed, self.profile['role_id'], 'tutorial_step', str(before)))
                    require(details['active_seconds'] == expected, 'Tutorial step duration mismatch')
            self.progress[task] += 1
        elif name == 'TaskComplete':
            require(task == self.task and self.started, 'Illegal completion')
            if task in self.progress:
                require(self.progress[task] == task_config(self.configs, task)['progress']['target_value'], 'Incomplete task')
            elif task == 'T04':
                require(self.party_completed, 'Normal party settlement missing')
            else:
                require(self.harvested, 'Harvest missing')
            self.task_index += 1
            self.started = False
        elif name == 'ActionPerformed':
            self._action(details, ts)
        elif name == 'PlantResult':
            require(self.task == 'T05' and self.started and self.planted is None and
                    task == 'T05' and details['crop_id'] == 'wheat' and details['activity_context'] == 'task' and
                    details['crop_cycle_id'] == self.crop_id, 'Illegal planting')
            self.planted = ts
        elif name == 'HarvestResult':
            require(self.task == 'T05' and self.started and self.mature_at() is not None and
                    ts - timedelta(seconds=details['active_seconds']) >= self.mature_at() and
                    not self.harvested and details['crop_cycle_id'] == self.crop_id and
                    type(details['boost_used']) is bool and details['boost_used'] == bool(self.boosted_at), 'Illegal harvest')
            self.harvested = True
        elif name == 'PartyMatchStart':
            slot = self.instances.get(details['party_instance_id'])
            require(slot is not None and self.registration == slot['party_slot_id'] and
                    ts == slot['start'] and self.party is None and task == 'T04' and
                    details['activity_context'] == 'task' and details['theme_id'] is None and
                    (self.session_limit-ts).total_seconds() >= 60, 'Illegal party entry')
            self.party = slot
            self.last_busy = ts
        elif name == 'PartyMatchEnd':
            require(self.party is not None and details['party_instance_id'] == self.party['party_instance_id'] and
                    details['end_reason'] in ('left', 'completed'), 'Illegal party end')
            require(ts <= self.party['end'], 'Party ended after schedule')
            if details['end_reason'] == 'completed':
                require(ts == self.party['end'], 'Premature normal settlement')
                self.party_completed = True
            else:
                require(ts < self.party['end'], 'Late early departure')
            self.party = None
            self.registration = None
            self.last_busy = ts

    def _action(self, details, ts):
        """Apply one of six registered actions with its target and timing evidence."""
        action, task = details['action_id'], details['task_id']
        target = details['target_id']
        kind = details['target_type']
        require(details['outcome'] in ('success', 'failed'), 'Unknown outcome')
        require(self.party is None, 'Other action during party')
        if action == 'task_work_segment':
            require(self.started and task == self.task and task in ('T01', 'T02') and
                    kind == 'task' and target == task, 'Illegal partial work')
            require(self.work + details['active_seconds'] < self.workload(), 'Partial work reaches node')
            self.work += details['active_seconds']
        elif action == 'fishing_attempt':
            if task == 'T03':
                require(self.task == 'T03' and self.started and self.progress['T03'] == 0 and
                        kind == 'fishing_task' and target == 'T03', 'Illegal tutorial fishing')
            else:
                require(task is None and self.tutorial_caught and kind == 'fishing_spot' and
                        target == task_config(self.configs, 'T03')['free_fishing']['spot_id'], 'Free fishing locked')
            _, duration = fishing_parameters(task_config(self.configs, 'T03'), self.successes, self.failures,
                make_rng(self.seed, self.profile['role_id'], 'fishing_duration', str(self.successes + self.failures + 1)))
            require(details['active_seconds'] == duration, 'Fishing duration differs from formula')
            if details['outcome'] == 'success':
                self.successes += 1
                if task == 'T03':
                    self.tutorial_caught = True
            else:
                self.failures += 1
        elif action == 'party_signup':
            slot = self.slots.get(target)
            config = task_config(self.configs, 'T04')['registration']
            require(self.task == 'T04' and self.started and task == 'T04' and kind == 'party_slot' and
                    slot is not None and 0 < (slot['start'] - ts).total_seconds() <= config['max_advance_minutes'] * 60 and
                    details['active_seconds'] == config['action_seconds'] and
                    (self.registration is None or self.slots[self.registration]['start'] <= ts), 'Illegal signup')
            self.registration = target
        elif action == 'use_acceleration':
            config = task_config(self.configs, 'T05')['acceleration']
            begin = ts - timedelta(seconds=details['active_seconds'])
            require(self.can_boost(begin, details['active_seconds']) and task == 'T05' and kind == 'crop_cycle' and
                    target == self.crop_id and details['active_seconds'] == config['active_seconds'], 'Illegal acceleration')
            self.boosted_at = ts
        elif action == 'wait_segment':
            require(task == self.task and self.started and details['wait_seconds'] <= 600, 'Invalid wait')
            if task == 'T04':
                require(kind == 'party_slot' and target == self.registration and ts <= self.slots[target]['start'], 'Invalid party wait')
            else:
                require(task == 'T05' and kind == 'crop_cycle' and target == self.crop_id and self.planted is not None and
                        ts <= self.mature_at(), 'Invalid crop wait')
        else:
            raise ValueError(f'Unregistered or disabled action {action}')
        if action != 'fishing_attempt':
            require(details['outcome'] == 'success', 'Unsupported failed action')
