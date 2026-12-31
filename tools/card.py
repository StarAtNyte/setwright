"""Let Cycles use the graphics card of this computer (imported by the scripts that run inside Blender)."""
import os

import bpy


def use_gpu():
    """'GPU' when Blender can use one, else 'CPU'. CYCLES_DEVICE=CPU leaves the card alone."""
    if os.environ.get('CYCLES_DEVICE') == 'CPU':
        return 'CPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
        except TypeError:  # not in this build of Blender
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            return 'GPU'
    return 'CPU'
