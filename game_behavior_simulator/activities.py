"""Enabled optional activity registry required by 07-03 §20 and 07-05 §2."""


def activity_registry(configs):
    """Resolve the single approved optional activity from its T03 configuration."""
    config = configs['07-04-03/task.json']['free_fishing']
    return [dict(activity_id=config['activity_id'], decision_category='explore_optional',
                 unlock_condition=config['unlock_condition'], target_type='fishing_spot',
                 target_id=config['spot_id'], event_name='ActionPerformed',
                 action_id=config['action_id'], enabled=config['enabled'])]
