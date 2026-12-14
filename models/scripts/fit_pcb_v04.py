"""Load the original V0.2 enclosure in Blender background mode. Save only a V0.4 fit copy."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

models = Path(__file__).resolve().parents[1]
folder = models/'v0.4'
out = folder/'Mianguang_Fit_V0.4.blend'
if Path(bpy.data.filepath).resolve() != models/'v0.2/Mianguang_Enclosure_V0.2.blend':
    raise RuntimeError('Load the original enclosure first')
ref = json.loads((folder/'pcb_reference.json').read_text())
positions = {v['designator']:v['reference_xy_mm'] for v in ref['components']}
curves = set()
for scene in bpy.data.scenes:
    scene.name = scene.name.replace('V02_', 'V04_')
    scene['pcb_release'] = 'V0.4'
    scene['fit_note'] = 'V0.2 enclosure and mounts, V0.4 PCB. Nominal envelopes only.'
    parts = {o.get('designator'):o for o in scene.objects if o.get('designator')}
    if parts.keys() != positions.keys():
        raise RuntimeError('Missing placement')
    for k, o in parts.items():
        x,y = positions[k]
        ox,oy = o['pcb_xy_mm']
        delta = Vector(((x-ox)/1000,0,(y-oy)/1000))
        o.location += delta
        o['pcb_xy_mm'] = [x,y]
        if k in ('J2','JP2','JP3'):
            mate, = [n for n in scene.objects if n.name.startswith('SR02_'+k+('_Mating_Plug' if k=='J2' else '_Removable_Shunt'))]
            mate.location += delta
            if k=='J2':
                mate['purchase_constraint'] = '10.4 x 3.34 mm envelope, 3.26 mm nominal to JP2. Confirm tolerance.'
    for o in scene.objects:
        if o.name.startswith('SR02_PCB_V02_66x56'):
            o.name = o.name.replace('PCB_V02','PCB_V04')
            o['source'] = 'pcb/release_v04/Mianguang_V0.4.epcb + PickPlace'
        if o.name.startswith('SR02_Harness_C1001') and o.data not in curves:
            curves.add(o.data)
            points = o.data.splines[0].bezier_points
            dest = Vector(((positions['J2'][0]-33)/1000,-.0016,(positions['J2'][1]+56)/1000))
            direction = (points[1].co-dest)/3
            points[0].co = dest
            points[0].handle_left = dest
            points[0].handle_right = dest+direction
            points[1].handle_left = points[1].co-direction
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
bpy.context.window.scene = bpy.data.scenes['Mianguang_V04_01_Desk']
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, copy=True)
