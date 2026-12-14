"""Measure the two native designs and exported copper. Run with pcb/qa/requirements.txt."""
import csv
import hashlib
import json
from itertools import product
from pathlib import Path

from shapely.geometry import Point
from shapely.ops import unary_union

import check_release as q
import check_fabrication as f
import gerber_checks as g

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT/'pcb/release_v03_precheck04'
NEW = ROOT/'pcb/release_v04'


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pin(a):
    return f"{a['ref']}.{a['pin']}"


def measure(folder):
    docs = q.inventory(folder)[0]
    fp = {d['head']['uuid']:d for d in docs if d['head']['docType']=='FOOTPRINT'}
    pcb = q.native_documents(next(folder.glob('*.epcb')).read_text())[0]
    comps = q.attributes(pcb)
    nets, _ = q.pcb_nets(pcb, comps)
    anchors, holes = g._native_points(pcb, comps, fp, nets)
    lands = {pin(a): f.pad_land(a, 0, 0, .000125) for a in anchors}
    tht = [pin(a) for a in anchors if a['d']]
    smd = sorted(set(lands)-set(tht))
    require((len(tht), len(smd)) == (34,29), 'Unexpected technology mix')
    gaps = sorted((lands[a].distance(lands[b]),a,b) for a,b in product(tht,smd))
    screws = {}
    for x in (17,49):
        point = Point(x,34)
        ranked = sorted((lands[a].distance(point)-2.8,a) for a in tht)
        screws[str(x)] = dict(center_xy_mm=[x,34], head_diameter_mm=5.6,
                              closest_pad=ranked[0][1], min_projected_gap_mm=ranked[0][0],
                              overlapped=[pad for gap,pad in ranked if gap < 0])
    xy = {k:[round(c['data'][axis]*g.MIL,4) for axis in ('x','y')] for k,c in comps.items()}
    gap = xy['J2'][0]-10.4/2-xy['JP2'][0]-5.08/2
    layers, drills, notes, unsupported = g._parse_zip(next(folder.glob('*.zip')))
    require(not notes and not unsupported, 'Cannot interpret Gerber')
    outline = g._outline(layers['outline'][1])
    require(max(abs(a-b) for a,b in zip(outline.bounds,(0,0,66,56)))<.001,'Board registration')
    copper = {s:g.copper_geometry(layers[s][1],.000125) for s in ['top','bottom']}
    # Test the branch on actual Gerber by removing only the F1.2 breakout.
    # Check both layers. No other 5V_SYS vias may bypass the cut.
    feed = lands['F1.2'].buffer(.15)
    parts = {s:g._polygons(c.difference(feed)) for s,c in copper.items()}
    ids = [(s,i) for s in parts for i in range(len(parts[s]))]
    groups = {i:{i} for i in ids}
    for hole in drills:
        if not hole['plated']:
            continue
        pt = Point(hole['x'],hole['y'])
        hits = [k for k in ids if parts[k[0]][k[1]].covers(pt)]
        require(len(hits)==2,'Barrel attribution')
        group = groups[hits[0]] | groups[hits[1]]
        for key in group:
            groups[key] = group
    def group_at(pad):
        (k,) = [k for k in ids if k[0]=='top' and parts['top'][k[1]].covers(lands[pad].centroid)]
        return groups[k]
    radar = group_at('J2.1')
    lamp = group_at('J3.1')
    require(radar==group_at('C4.1')==group_at('C5.1'), 'Radar local capacitors')
    require(lamp==group_at('C1.1')==group_at('D1.2'), 'Main bulk supply')
    bottom = g._polygons(copper['bottom'])
    holes_geo = unary_union([g._disk(d['x'],d['y'],d['d']/2,.000125) for d in drills])
    plane = max(bottom, key=lambda part:part.area)
    ground_pins = [pin(a) for a in anchors if a['net']=='GND' and a['d']]
    covered = [k for k in ground_pins if plane.covers(lands[k].centroid)]
    measured = dict(
        gerber_sha256=sha(next(folder.glob('*.zip'))),
        mixed_pairs=len(gaps), min_gap_mm=gaps[0][0], closest=gaps[0][1:],
        below_3mm=[row for row in gaps if row[0]<3],
        m3_head_to_tht=screws, J2_JP2_nominal_x_gap_mm=gap,
        separate_after_F1_pad_cut=radar.isdisjoint(lamp),
        bottom_largest_island_drilled_mm2=plane.difference(holes_geo).area,
        bottom_largest_island_ground_pins=sorted(covered),
        bottom_total_drilled_copper_mm2=copper['bottom'].difference(holes_geo).area)
    return measured, xy, nets, anchors, holes, comps


def main():
    before, old, oldnets, *_ = measure(OLD)
    after, new, newnets, anchors, holes, comps = measure(NEW)
    require(oldnets == newnets and len(newnets)==23,'Pin mapping changed')
    require(sha(next(OLD.glob('BOM*.csv')))==sha(next(NEW.glob('BOM*.csv'))), 'BOM changed')
    moves = {ref:[old[ref],new[ref]] for ref in sorted(old) if old[ref]!=new[ref]}
    require(set(moves)==set('J2 JP2 JP3 C4 C5 R1 R3'.split()), 'Unexpected moves')
    require(after['min_gap_mm']>=3.2 and after['J2_JP2_nominal_x_gap_mm']>=3, 'Assembly gap')
    require(min(s['min_projected_gap_mm'] for s in after['m3_head_to_tht'].values())>=2, 'Screw head')
    require(not before['separate_after_F1_pad_cut'] and after['separate_after_F1_pad_cut'], '5V fanout')
    require({'J1.2','U1.13','J2.2'} <= set(after['bottom_largest_island_ground_pins']), 'Ground plane')
    data = dict(status='PASS', before=before, after=after, moves_mm=moves,
                identical_csv_bom=True, identical_pad_nets=True,
                scope='Nominal geometry only. Screw centers from V0.2 mounting model. No solder fillet or tolerances.')
    (ROOT/'pcb/qa/v04/layout_delta.json').write_text(json.dumps(data,indent=2)+'\n')
    sources = [next(NEW.glob(pattern)) for pattern in ('*.epro2','*.epcb','PickPlace*.csv','*.zip')]
    with sources[2].open(encoding='utf-8-sig') as csvfile:
        positions = {r['Designator']:[float(r[k].removesuffix('mm')) for k in ['Ref X','Ref Y']]
                     for r in csv.DictReader(csvfile)}
    require(positions==new,'CPL references disagree')
    reference = dict(
        pcb_release='V0.4', sources=[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in sources],
        board=dict(mounting_holes=[dict(center_xy_mm=[h['x'],h['y']],diameter_mm=h['d'])
                                   for h in holes if not h['plated']]),
        components=[dict(designator=k,reference_xy_mm=new[k],rotation=comps[k]['data']['angle'],
                         pads=[dict(pin=a['pin'],center_xy_mm=[a['x'],a['y']])
                               for a in anchors if a['ref']==k]) for k in sorted(new)])
    (ROOT/'models/v0.4/pcb_reference.json').write_text(json.dumps(reference,indent=2)+'\n')
    print(json.dumps(data,indent=2))


if __name__=='__main__':
    main()
