"""Role initialization and personal playable calendars from 07-03 §§1–4,15."""
from datetime import datetime, timedelta
from .probability import allocate, make_rng


def initialize(count, seed, batch_id, configs):
    """Generate 14-field immutable profiles and balanced seven-day cohort offsets."""
    persona = configs['07-03/section-12.1.json']
    availability = configs['07-03/section-12.2.json']['availability']
    assigned = [key for key, size in allocate(count, persona['persona_mix']).items()
                for _ in range(size)]
    make_rng(seed, 0, 'population', 'persona_shuffle').shuffle(assigned)
    cohorts = [index % 7 for index in range(count)]
    make_rng(seed, 0, 'population', 'cohort_shuffle').shuffle(cohorts)
    profiles = []
    for index, persona_id in enumerate(assigned, 1):
        role = 1000000000 + index
        profile = dict(batch_id=batch_id, role_id=role, account=f'demo-{role}',
                       role_name=f'Player{index:05}', persona_id=persona_id)
        concentration = persona['trait_sampling']['concentration']
        for name, mean in persona['trait_sampling']['means'][persona_id].items():
            profile[name] = float(make_rng(seed, role, 'traits', name).beta(
                mean * concentration, (1 - mean) * concentration))
        profile['availability_profile_id'] = str(make_rng(seed, role, 'availability', 'template').choice(
            availability['template_order'], p=availability['persona_template_weights'][persona_id]))
        profile['schedule_shift_minutes'] = int(make_rng(seed, role, 'availability', 'shift').choice(
            availability['shift_minutes']))
        rng = make_rng(seed, role, 'availability', 'scale')
        scale = rng.normal(availability['scale_mean'], availability['scale_std'])
        while not availability['scale_min'] <= scale <= availability['scale_max']:
            scale = rng.normal(availability['scale_mean'], availability['scale_std'])
        profile['availability_scale'] = float(scale)
        profiles.append(profile)
    return profiles, cohorts


def calendar(profile, day, configs):
    """Return shifted legal datetime windows and integer daily online budget."""
    template = configs['07-03/section-12.2.json']['availability']['templates'][
        profile['availability_profile_id']]
    prefix = 'weekend' if day.weekday() >= 5 else 'weekday'
    shift = timedelta(minutes=profile['schedule_shift_minutes'])
    windows = [(datetime.combine(day, datetime.strptime(start, '%H:%M').time()) + shift,
                datetime.combine(day, datetime.strptime(end, '%H:%M').time()) + shift)
               for start, end in template[prefix + '_windows']]
    budget = int(template[prefix + '_budget_minutes'] * profile['availability_scale'] * 60)
    return windows, budget
