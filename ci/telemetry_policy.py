"""Pure polling policy. Explicit recording keeps the original 2 s cadence."""
def poll_policy(active, visible, recording):
    if recording:return 2000,True,bool(active and visible)
    if active and visible:return 2000,True,True
    return (5000 if visible else 15000),False,False
