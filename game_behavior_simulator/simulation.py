"""Calendar-driven sessions and D01–D05 decisions for the approved scenario."""
from datetime import datetime, timedelta
import math
from .probability import make_rng, logistic, utility, softmax, triangular
from .profiles import calendar
from .rules import RoleState, task_config, fishing_parameters, FORMAT


def build_slots(start, cutoff, configs):
    """Build shared deterministic daily party slots and one-instance mappings."""
    schedule = task_config(configs, 'T04')['schedule']
    result = []
    day = start
    while day < cutoff:
        times = list(schedule['daytime_start_times'])
        evening = schedule['evening']
        current = datetime.combine(day.date(), datetime.strptime(evening['start'], '%H:%M').time())
        last = datetime.combine(day.date(), datetime.strptime(evening['last_start'], '%H:%M').time())
        while current <= last:
            times.append(current.strftime('%H:%M'))
            current += timedelta(minutes=evening['interval_minutes'])
        for time in times:
            at = datetime.combine(day.date(), datetime.strptime(time, '%H:%M').time())
            result.append(dict(party_slot_id='PS-' + at.strftime('%Y%m%d-%H%M'),
                               party_instance_id='PM-' + at.strftime('%Y%m%d-%H%M') + '-001',
                               start=at, end=at + timedelta(seconds=schedule['party_duration_seconds'])))
        day += timedelta(days=1)
    return result


class Simulator:
    """Simulate a role from real calendar opportunities, retaining replay-checked state."""

    def __init__(self, profile, seed, configs, slots, emit):
        self.profile = profile
        self.seed = seed
        self.configs = configs
        self.slots = slots
        self.state = RoleState(profile, seed, configs, slots)
        self.write = emit
        self.frustration = 0.0
        self.active = 0
        self.wait_accumulated = 0
        self.last_wait = False
        self.session_number = 0
        self.rejected = set()
        self.now = None

    def rng(self, stream, key):
        """Create an isolated semantic opportunity stream for this role."""
        return make_rng(self.seed, self.profile['role_id'], stream, str(key))

    def emit(self, name, details):
        """Commit replay-validated events before sending them to the output sink."""
        seq = self.state.seq + 1
        stamp = self.now.strftime(FORMAT)
        event = dict(ts=stamp, account=self.profile['account'], role_id=self.profile['role_id'],
                     role_name=self.profile['role_name'], event_name=name,
                     event_id=f'{self.profile["role_id"]}-{seq:06}',
                     session_id=f'{self.profile["role_id"]}-s{self.session_number}',
                     event_seq=seq, ingested_at=stamp, details=details)
        try:
            self.state.apply(event)
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(f'{event["event_id"]} at {stamp}, {name}: {error}') from error
        self.write(event)

    def context(self):
        """Derive current dynamic decision inputs from elapsed time and persistent state."""
        state = self.state
        progress = 0
        pressure = 0
        if state.task in state.progress:
            config = task_config(self.configs, state.task)['progress']
            progress = (state.progress[state.task] - config['initial_value']) / (config['target_value'] - config['initial_value'])
        elif state.task == 'T04' and state.registration:
            progress = task_config(self.configs, 'T04')['progress_ratio']['registered']
            pressure = max(0, (state.slots[state.registration]['start'] - self.now).total_seconds())
        elif state.task == 'T05' and state.planted:
            ratios = task_config(self.configs, 'T05')['progress_ratio']
            progress = ratios['ready'] if self.now >= state.mature_at() else ratios['growing']
            pressure = max(0, (state.mature_at() - self.now).total_seconds())
        return dict(has_pending_task=int(state.started), fatigue=min(1, self.active / self.initial_seconds),
                    remaining_time_ratio=max(0, (self.session_end - self.now).total_seconds() / self.initial_seconds),
                    recent_frustration=self.frustration, wait_pressure=min(1, pressure / 3600),
                    progress_near_completion=progress, is_weekend=int(self.now.weekday() >= 5))

    def binary(self, name, key):
        """Evaluate a configured D03–D05 decision once for its stable opportunity."""
        model = self.configs['07-03/section-12.5.json'][name]
        probability = logistic(utility(model, self.profile, self.context()))
        return self.rng(name, key).random() < probability

    def spend(self, seconds, active=True):
        """Advance actual occupied time, updating fatigue and continuous wait experience."""
        self.now += timedelta(seconds=seconds)
        if active:
            self.active += seconds
            self.wait_accumulated = 0
            self.last_wait = False
        else:
            previous = self.wait_accumulated // 600 if self.last_wait else 0
            self.wait_accumulated = self.wait_accumulated + seconds if self.last_wait else seconds
            self.frustration = min(1, self.frustration + .08 * (self.wait_accumulated // 600 - previous))
            self.last_wait = True

    def action(self, action, kind, target, task, seconds, outcome='success'):
        """Record a completed registered action and its unique occupied interval."""
        self.spend(seconds, active=action != 'wait_segment')
        timing = 'wait_seconds' if action == 'wait_segment' else 'active_seconds'
        self.emit('ActionPerformed', dict(action_id=action, target_type=kind, target_id=target,
                                          outcome=outcome, task_id=task, **{timing: seconds}))
        if outcome == 'failed':
            self.frustration = min(1, self.frustration + .25)

    def progress(self, seconds=None):
        """Record a completed key step and then a legal task completion if reached."""
        task = self.state.task
        config = task_config(self.configs, task)
        before = self.state.progress[task]
        details = dict(task_id=task, progress_key=config['progress']['key'], value_before=before, value_after=before + 1)
        if seconds is not None:
            details['active_seconds'] = seconds
        self.emit('TaskProgress', details)
        self.frustration = max(0, self.frustration - .10)
        if self.state.progress[task] == config['progress']['target_value']:
            self.complete()

    def complete(self):
        """Complete only after the authoritative replay state accepts the evidence."""
        self.emit('TaskComplete', dict(task_id=self.state.task))
        self.frustration = max(0, self.frustration - .15)

    def fishing(self, available, tutorial):
        """Execute a full attempt, keeping the same candidate when time is insufficient."""
        number = self.state.successes + self.state.failures + 1
        chance, duration = fishing_parameters(task_config(self.configs, 'T03'), self.state.successes,
            self.state.failures, self.rng('fishing_duration', number))
        if duration > available:
            return False
        success = self.rng('fishing_result', number).random() < chance
        self.action('fishing_attempt', 'fishing_task' if tutorial else 'fishing_spot',
                    'T03' if tutorial else task_config(self.configs, 'T03')['free_fishing']['spot_id'],
                    'T03' if tutorial else None, duration, 'success' if success else 'failed')
        if tutorial and success:
            self.progress()
        return True

    def next_slot(self):
        """Find the earliest future slot satisfying completed signup timing."""
        config = task_config(self.configs, 'T04')['registration']
        finish = self.now + timedelta(seconds=config['action_seconds'])
        return next((slot for slot in self.slots if 0 < (slot['start'] - finish).total_seconds() <= config['max_advance_minutes'] * 60), None)

    def discrete_duration(self, task):
        """Return the unchanged full duration of the next discrete candidate."""
        state = self.state
        config = task_config(self.configs, task)
        if task == 'T03':
            step = state.progress[task]
            if step == 0:
                return self.fishing_duration()
            return triangular(config['steps'][step]['duration_seconds'], self.rng('tutorial_step', step))
        if task == 'T05':
            if state.planted is None:
                return triangular(config['planting']['duration_seconds'], self.rng('planting', state.crop_id))
            if self.now >= state.mature_at():
                return triangular(config['harvesting']['duration_seconds'], self.rng('harvest', state.crop_id))
            return config['acceleration']['active_seconds']
        return 1

    def fishing_duration(self):
        """Inspect a stable full attempt duration without consuming other streams."""
        number = self.state.successes + self.state.failures + 1
        return fishing_parameters(task_config(self.configs, 'T03'), self.state.successes,
            self.state.failures, self.rng('fishing_duration', number))[1]

    def mainline(self, available):
        """Execute one eligible T01–T05 mainline step, preserving partial work."""
        state = self.state
        task = state.task
        config = task_config(self.configs, task)
        if not state.started:
            self.emit('TaskStart', dict(task_id=task))
        if task in ('T01', 'T02'):
            seconds = min(state.workload() - state.work, available)
            if task == 'T02':
                key = f'{task}/{state.progress[task]}/{state.work}'
                seconds = min(seconds, triangular(config['work_segments'], self.rng('work_segment', key), '_seconds'))
            if seconds == state.workload() - state.work:
                self.spend(seconds)
                self.progress(seconds)
            else:
                self.action('task_work_segment', 'task', task, task, seconds)
        elif task == 'T03':
            step = state.progress[task]
            if step == 0:
                return self.fishing(available, True)
            duration = triangular(config['steps'][step]['duration_seconds'], self.rng('tutorial_step', step))
            if duration > available:
                return False
            self.spend(duration)
            self.progress(duration)
        elif task == 'T04':
            slot = self.next_slot()
            if slot is None or available < config['registration']['action_seconds']:
                return False
            self.action('party_signup', 'party_slot', slot['party_slot_id'], task, config['registration']['action_seconds'])
        elif state.planted is None:
            duration = triangular(config['planting']['duration_seconds'], self.rng('planting', state.crop_id))
            if duration > available:
                return False
            self.spend(duration)
            self.emit('PlantResult', dict(crop_cycle_id=state.crop_id, crop_id=config['tutorial_crop']['crop_id'],
                       activity_context='task', task_id=task, active_seconds=duration))
        elif self.now >= state.mature_at():
            duration = triangular(config['harvesting']['duration_seconds'], self.rng('harvest', state.crop_id))
            if duration > available:
                return False
            self.spend(duration)
            self.emit('HarvestResult', dict(crop_cycle_id=state.crop_id, boost_used=bool(state.boosted_at), active_seconds=duration))
            self.complete()
        else:
            key = self.now.strftime(FORMAT)
            self.rejected.add(('boost', key))
            if self.binary('farm_boost', state.crop_id + '/' + key):
                self.action('use_acceleration', 'crop_cycle', state.crop_id, task, config['acceleration']['active_seconds'])
        return True

    def wait(self, available):
        """Execute D04-approved party waiting or short-term crop waiting."""
        state = self.state
        key = self.now.strftime(FORMAT)
        if state.task == 'T04':
            self.rejected.add(('wait', key))
            if not self.binary('party_wait', state.registration + '/' + key):
                return
            target, kind = state.registration, 'party_slot'
            until = state.slots[target]['start']
        else:
            target, kind = state.crop_id, 'crop_cycle'
            prompt = state.planted + timedelta(seconds=task_config(self.configs, 'T05')['acceleration']['tutorial_prompt_delay_seconds'])
            until = prompt if self.now < prompt else state.mature_at()
        seconds = min(600, available, int((until - self.now).total_seconds()))
        if seconds > 0:
            self.action('wait_segment', kind, target, state.task, seconds)

    def party(self):
        """Schedule exact entry and D05 checks, with actual time-limit departures."""
        state = self.state
        slot = state.slots[state.registration]
        remaining = (self.session_end - self.now).total_seconds()
        if remaining < task_config(self.configs, 'T04')['registration']['entry_min_remaining_seconds']:
            state.registration = None
            return
        self.emit('PartyMatchStart', dict(party_instance_id=slot['party_instance_id'], theme_id=None,
                                         activity_context='task', task_id='T04'))
        interval = self.configs['07-03/section-12.5.json']['party_leave']['check_interval_seconds']
        while self.now < min(slot['end'], self.session_end):
            seconds = int((min(self.now + timedelta(seconds=interval), slot['end'], self.session_end) - self.now).total_seconds())
            self.spend(seconds)
            if self.now >= slot['end'] or self.now >= self.session_end:
                break
            if self.binary('party_leave', slot['party_instance_id'] + '/' + self.now.strftime(FORMAT)):
                break
        reason = 'completed' if self.now == slot['end'] else 'left'
        self.emit('PartyMatchEnd', dict(party_instance_id=slot['party_instance_id'], end_reason=reason))
        if reason == 'completed':
            self.complete()

    def session(self, end):
        """Run D02 until voluntary exit or the actual personal session limit."""
        self.session_end = end
        self.initial_seconds = int((end - self.now).total_seconds())
        self.active = 0
        self.last_wait = False
        self.wait_accumulated = 0
        self.session_number += 1
        self.emit('LoginRole', {})
        decision = 0
        while self.now < end:
            state = self.state
            if state.registration:
                at = state.slots[state.registration]['start']
                if at < self.now:
                    state.registration = None
                elif at == self.now:
                    self.party()
                    continue
            available = int((end - self.now).total_seconds())
            if state.registration:
                available = min(available, int((state.slots[state.registration]['start'] - self.now).total_seconds()))
            eligible = ['end_session']
            task = state.task
            key = self.now.strftime(FORMAT)
            if task in ('T01', 'T02', 'T03'):
                if task != 'T03' or self.discrete_duration(task) <= available:
                    eligible.append('advance_mainline')
            elif task == 'T04':
                if state.registration is None and available >= 5 and self.next_slot():
                    eligible.append('advance_mainline')
                elif state.registration and ('wait', key) not in self.rejected:
                    eligible.append('wait')
            elif task == 'T05':
                config = task_config(self.configs, task)
                if state.planted is None or self.now >= state.mature_at():
                    if self.discrete_duration(task) <= available:
                        eligible.append('advance_mainline')
                else:
                    prompt = state.planted + timedelta(seconds=config['acceleration']['tutorial_prompt_delay_seconds'])
                    if state.can_boost(self.now, available) and ('boost', key) not in self.rejected:
                        eligible.append('advance_mainline')
                    wait_until = prompt if self.now < prompt else state.mature_at()
                    if 0 < (wait_until - self.now).total_seconds() <= config['waiting']['max_wait_step_seconds']:
                        eligible.append('wait')
            if state.tutorial_caught and self.fishing_duration() <= available:
                eligible.append('explore_optional')
            model = self.configs['07-03/section-12.4.json']
            probabilities = softmax({name: utility(model['actions'][name], self.profile, self.context())
                                     for name in eligible}, model['temperature'])
            decision += 1
            selected = self.rng('session_action', f's{self.session_number}/{decision}').choice(
                list(probabilities), p=list(probabilities.values()))
            if selected == 'end_session':
                break
            if selected == 'advance_mainline' and not self.mainline(available):
                # A complete discrete operation cannot fit. This is an actual
                # session exit, with the same candidate retained for next login.
                break
            if selected == 'explore_optional' and not self.fishing(available, False):
                if state.registration:
                    # Discrete fishing cannot cross scheduled auto-entry.
                    self.spend(available, active=False)
                else:
                    break
            if selected == 'wait':
                self.wait(available)
        self.emit('SessionEnd', {})

    def run(self, cohort_day, cutoff):
        """Generate first login and subsequent window-normalized D01 opportunities."""
        state = self.state
        day = cohort_day
        first = True
        while day < cutoff:
            windows, budget = calendar(self.profile, day.date(), self.configs)
            completed = 0
            used = 0
            if first:
                minimum = self.configs['07-03/section-12.2.json']['availability']['first_login_min_remaining_minutes'] * 60
                lengths = [(end - start).total_seconds() - minimum for start, end in windows]
                rng = self.rng('first_login', 'window')
                chosen = int(rng.choice(len(windows), p=[value / sum(lengths) for value in lengths]))
            else:
                chosen = 0
            for index, (start, end) in enumerate(windows):
                if index < chosen or used >= budget:
                    continue
                key = f'{day:%Y-%m-%d}/{index}'
                minimum = 300 if first else 1
                login = start + timedelta(seconds=int(self.rng('login_time', key).integers(0, int((end-start).total_seconds()) - minimum + 1)))
                if state.last_ts:
                    decay_hours = max(0, (login - state.last_ts).total_seconds() / 3600)
                    frustration = self.frustration * 2 ** (-decay_hours / 48)
                else:
                    frustration = self.frustration
                if not first:
                    model_name = 'extra_login' if completed else 'return_login'
                    context = dict(has_pending_task=int(state.started), recent_frustration=frustration,
                                   is_weekend=int(day.weekday() >= 5), sessions_completed_today=completed,
                                   daily_budget_remaining_ratio=(budget-used)/budget)
                    probability = logistic(utility(self.configs['07-03/section-12.3.json'][model_name], self.profile, context))
                    if not completed:
                        probability = 1 - (1 - probability) ** (1 / len(windows))
                    if self.rng(model_name, key).random() >= probability:
                        continue
                self.frustration = frustration
                self.now = login
                model = self.configs['07-03/section-12.2.json']['session_model']
                planned = math.ceil(self.rng('session_duration', key).triangular(model['min_minutes'], model['mode_minutes'], model['max_minutes']) * 60 *
                                    (model['engagement_intercept'] + model['engagement_coefficient'] * self.profile['engagement']))
                duration = min(planned, int((end-login).total_seconds()), budget-used)
                self.session(login + timedelta(seconds=duration))
                used += int((self.now-login).total_seconds())
                completed += 1
                first = False
            day += timedelta(days=1)
