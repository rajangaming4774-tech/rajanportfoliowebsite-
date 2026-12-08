# Stage 7: website-accurate traffic (signals, wheels, braking) and the 45 pedestrians.
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage7.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); open(LOG, 'w').write('\n'.join(out))
eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MATS = '/Game/City/Materials'; WEB = '/Game/City/Web'; BPS = '/Game/City/Blueprints'
KW = unreal.AttachmentRule.KEEP_WORLD

def srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return unreal.LinearColor(v[0], v[1], v[2], 1)
_mi = {}
def flat(name, colour, rough=0.8, emissive=0.0):
    if name in _mi: return _mi[name]
    full = MATS + '/MI_' + name
    if eal.does_asset_exist(full): mi = unreal.load_asset(full)
    else:
        mi = tools.create_asset('MI_' + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, unreal.load_asset(MATS + '/M_Flat'))
    mel.set_material_instance_vector_parameter_value(mi, 'Color', srgb(colour))
    mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
    mel.set_material_instance_scalar_parameter_value(mi, 'Emissive', emissive)
    eal.save_loaded_asset(mi); _mi[name] = mi
    return mi
def hidden_mat():
    full = MATS + '/M_Hidden'
    if eal.does_asset_exist(full): return unreal.load_asset(full)
    m = tools.create_asset('M_Hidden', MATS, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 0); c.set_editor_property('r', 0.0)
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_OPACITY_MASK)
    m.set_editor_property('used_with_skeletal_mesh', True)
    mel.recompile_material(m); eal.save_loaded_asset(m)
    return m
def vc_material(slot):
    key = slot.split('.')[0]
    if key.startswith('VC_Glow'): return unreal.load_asset(MATS + '/M_VC_Glow')
    full = MATS + '/MI_' + key
    if eal.does_asset_exist(full): return unreal.load_asset(full)
    rough, metal = 0.9, 0.0
    for part in key.split('_'):
        if part.startswith('r') and part[1:].isdigit(): rough = int(part[1:]) / 100.0
        if part.startswith('m') and part[1:].isdigit(): metal = int(part[1:]) / 100.0
    m = tools.create_asset('MI_' + key, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(m, unreal.load_asset(MATS + '/M_VC_Lit'))
    mel.set_material_instance_scalar_parameter_value(m, 'Roughness', rough)
    mel.set_material_instance_scalar_parameter_value(m, 'Metallic', metal)
    mel.set_material_instance_scalar_parameter_value(m, 'Gamma', 1.0)
    eal.save_loaded_asset(m); return m
def assets_in(path, cls):
    res = []
    for p in eal.list_assets(path, True):
        a = unreal.load_asset(p.split('.')[0])
        if isinstance(a, cls): res.append(a)
    return res
def do_import(filename, dest, cls):
    if assets_in(dest, cls): return
    t = unreal.AssetImportTask(); t.filename = filename; t.destination_path = dest
    t.automated = True; t.save = True; t.replace_existing = True
    tools.import_asset_tasks([t])
def sma(mesh, loc, rot, movable=True, collide=False, shadow=True):
    a = ell.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE if movable else unreal.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    if not collide: c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_cast_shadow(shadow)
    return a
def rot(yaw=0.0, pitch=0.0, roll=0.0): return unreal.Rotator(roll, pitch, yaw)

def step_assets(T):
    for name in sorted(set(v['mesh'] for v in T['vehicles'])):
        do_import(os.path.join(SRC, 'web', name + '.glb'), WEB + '/' + name, unreal.StaticMesh)
        for mesh in assets_in(WEB + '/' + name, unreal.StaticMesh):
            for i, sm in enumerate(mesh.static_materials):
                slot = str(sm.material_slot_name); mn = sm.material_interface.get_name() if sm.material_interface else ''
                key = slot if slot.startswith('VC_') else (mn if mn.startswith('VC_') else (mesh.get_name() if mesh.get_name().startswith('VC_') else None))
                if key: mesh.set_material(i, vc_material(key))
            eal.save_loaded_asset(mesh, False)
        log('body', name, len(assets_in(WEB + '/' + name, unreal.StaticMesh)))
    for w in ('saree', 'salwar'):
        do_import(os.path.join(SRC, 'woman-%s.glb' % w), '/Game/Characters/Women/' + w, unreal.SkeletalMesh)
    flatp = unreal.load_asset(MATS + '/M_Flat')
    flatp.set_editor_property('used_with_skeletal_mesh', True); mel.recompile_material(flatp); eal.save_loaded_asset(flatp)

def step_clear():
    n = 0
    for a in ell.get_all_level_actors():
        fp = str(a.get_folder_path())
        if fp.startswith('Traffic') or fp.startswith('Signals') or fp.startswith('People'):
            ell.destroy_actor(a); n += 1
    log('cleared', n)

def step_vehicles(T):
    vcls = eal.load_blueprint_class(BPS + '/BP_Vehicle'); wcls = eal.load_blueprint_class(BPS + '/BP_Wheel')
    cube = unreal.load_asset('/Engine/BasicShapes/Cube'); cyl = unreal.load_asset('/Engine/BasicShapes/Cylinder')
    tyre = flat('Tyre', '#161616', 0.95); hub = flat('Hub', '#b9bec3', 0.35)
    made = []
    for vi, v in enumerate(T['vehicles']):
        n = v['n']; pts = [unreal.Vector(v['pts'][2 * i] * 100, v['pts'][2 * i + 1] * 100, 0) for i in range(n)]
        step = v['step'] * 100; d0 = v['start'] * 100
        i0 = int(d0 / step) % n; pa = pts[i0]; pb = pts[(i0 + 1) % n]
        fx, fy = pb.x - pa.x, pb.y - pa.y; l = math.hypot(fx, fy) or 1; fx /= l; fy /= l
        t = d0 / step - int(d0 / step)
        front = unreal.Vector(pa.x + (pb.x - pa.x) * t, pa.y + (pb.y - pa.y) * t, 0)
        yaw = math.degrees(math.atan2(fy, fx))
        fz = v['frontZ'] * 100; wb = v['wheelbase'] * 100
        loc = unreal.Vector(front.x - fx * fz, front.y - fy * fz, 0)
        mv = ell.spawn_actor_from_class(vcls, loc, rot(yaw))
        label = 'Veh_%d_%s' % (vi, v['mesh'][5:]); mv.set_actor_label(label); mv.set_folder_path('Traffic')
        mv.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        ents = v['entries'] or [{'s': 0, 'offset': 0, 'ns': True}]
        nxt = 0
        for k, e in enumerate(ents):
            if e['s'] * 100 > d0 + v['ahead'] * 100: nxt = k; break
        props = {'Pts': pts, 'Lim': [x * 100 for x in v['lim']], 'StepLen': step, 'Total': v['total'] * 100, 'NF': float(n),
                 'D': d0, 'V': v['cruise'] * 60.0, 'Accel': v['accel'] * 100, 'Brake': v['brake'] * 100, 'FrontZ': fz, 'Wheelbase': wb,
                 'Ahead': v['ahead'] * 100, 'Behind': v['behind'] * 100, 'HalfWidth': v['halfWidth'] * 100,
                 'EntS': [e['s'] * 100 for e in ents], 'EntOff': [float(e['offset']) for e in ents], 'EntNS': [bool(e['ns']) for e in ents],
                 'HasSignals': bool(v['entries']), 'NextEnt': nxt, 'Rear': unreal.Vector(front.x - fx * wb, front.y - fy * wb, 0)}
        for k, val in props.items(): mv.set_editor_property(k, val)
        sub = 'Traffic/' + label
        for m in assets_in(WEB + '/' + v['mesh'], unreal.StaticMesh):
            a = sma(m, loc, rot(yaw - 90)); a.set_actor_label(label + '_' + m.get_name()); a.set_folder_path(sub)
            a.attach_to_actor(mv, '', KW, KW, KW, False)
        w_, h_, len_, cz = v['size']
        c = sma(cube, unreal.Vector(loc.x + fx * cz * 100, loc.y + fy * cz * 100, h_ * 50), rot(yaw), True, True, False)
        c.set_actor_scale3d(unreal.Vector(len_, w_, h_)); c.set_actor_hidden_in_game(True)
        c.set_actor_label(label + '_Collision'); c.set_folder_path(sub); c.attach_to_actor(mv, '', KW, KW, KW, False)
        rx, ry = -fy, fx
        for wi, w in enumerate(v['wheels']):
            wl = unreal.Vector(loc.x + fx * w['z'] * 100 - rx * w['x'] * 100, loc.y + fy * w['z'] * 100 - ry * w['x'] * 100, w['r'] * 100)
            piv = ell.spawn_actor_from_class(wcls, wl, rot(yaw)); piv.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            piv.set_actor_label('%s_Wheel%d' % (label, wi)); piv.set_folder_path(sub)
            piv.set_editor_property('Vehicle', mv); piv.set_editor_property('Radius', w['r'] * 100.0); piv.set_editor_property('IsFront', w['z'] > 0)
            piv.attach_to_actor(mv, '', KW, KW, KW, False)
            for nm, mat, rr, ww in (('Tyre', tyre, w['r'], w['w']), ('Hub', hub, w['r'] * 0.55, w['w'] + 0.02)):
                a = sma(cyl, wl, rot(yaw, 0, 90)); a.set_actor_scale3d(unreal.Vector(rr * 2, rr * 2, ww))
                a.static_mesh_component.set_material(0, mat)
                a.set_actor_label('%s_Wheel%d_%s' % (label, wi, nm)); a.set_folder_path(sub); a.attach_to_actor(piv, '', KW, KW, KW, False)
        made.append((v, mv))
    lanes = {}
    for v, mv in made: lanes.setdefault((v['loop'], v['dir']), []).append((v['start'], mv))
    for key, lst in lanes.items():
        lst.sort(key=lambda x: x[0])
        for i, (s, mv) in enumerate(lst):
            mv.set_editor_property('Lead', lst[(i + 1) % len(lst)][1])
        log('lane', key, [x[1].get_actor_label() for x in lst])
    log('vehicles', len(made))

def step_lamps(T):
    lcls = eal.load_blueprint_class(BPS + '/BP_SignalLamp'); sph = unreal.load_asset('/Engine/BasicShapes/Sphere')
    ON = {'red': '#ff2a1a', 'amber': '#ffb000', 'green': '#20e070'}; OFF = {'red': '#3a0d0a', 'amber': '#3a2a08', 'green': '#0b2a16'}
    COL = {'red': 0, 'amber': 1, 'green': 2}
    groups = {}
    for L in T['lamps']:
        p = unreal.Vector(L['x'] * 100, L['z'] * 100, L['y'] * 100)
        o = sma(sph, p, rot(), False, False, False); o.set_actor_scale3d(unreal.Vector(0.2, 0.2, 0.2))
        o.static_mesh_component.set_material(0, flat('LampOff_' + L['col'], OFF[L['col']], 0.6)); o.set_folder_path('Signals/Off')
        key = (L['j'], L['ns'], L['col'])
        if key not in groups:
            g = ell.spawn_actor_from_class(lcls, p, rot()); g.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            g.set_editor_property('Offset', float(L['offset'])); g.set_editor_property('IsNS', bool(L['ns'])); g.set_editor_property('Col', COL[L['col']])
            g.set_actor_label('Signal_j%d_%s_%s' % (L['j'], 'ns' if L['ns'] else 'ew', L['col'])); g.set_folder_path('Signals')
            groups[key] = g
        a = sma(sph, p, rot(), True, False, False); a.set_actor_scale3d(unreal.Vector(0.24, 0.24, 0.24))
        a.static_mesh_component.set_material(0, flat('LampOn_' + L['col'], ON[L['col']], 0.4, 12.0)); a.set_folder_path('Signals/On')
        a.attach_to_actor(groups[key], '', KW, KW, KW, False)
    log('lamps', len(T['lamps']), 'groups', len(groups))

def step_people(P):
    rajan = unreal.load_asset('/Game/Characters/Rajan/Rajan/SkeletalMeshes/Rajan')
    rskel = rajan.skeleton
    meshes = {'/models/rajan-v6.glb': rajan}
    for w in ('saree', 'salwar'):
        ms = assets_in('/Game/Characters/Women/' + w, unreal.SkeletalMesh)
        log('woman', w, ms, [str(m.material_slot_name) for m in ms[0].materials] if ms else None)
        if ms:
            meshes['/models/woman-%s.glb' % w] = ms[0]
            sk = ms[0].skeleton
            try:
                sk.add_compatible_skeleton(rskel); eal.save_loaded_asset(sk); log('compat ok', sk.get_name())
            except Exception as ex:
                log('compat failed', ex)
    log('rajan slots', [str(m.material_slot_name) for m in rajan.materials])
    walk = unreal.load_asset('/Game/Characters/Rajan/Anims/MF_Unarmed_Walk_Fwd_Rajan'); idle = unreal.load_asset('/Game/Characters/Rajan/Anims/MM_Idle_Rajan')
    hid = hidden_mat(); wcls = eal.load_blueprint_class(BPS + '/BP_Walker')
    def body(n, loc, r):
        a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, loc, r)
        c = a.skeletal_mesh_component; mesh = meshes.get(n['model'], rajan)
        c.set_skeletal_mesh_asset(mesh)
        for i, m in enumerate(mesh.materials):
            slot = str(m.material_slot_name)
            if slot == 'Shades': c.set_material(i, hid)
            elif slot in n['colors']: c.set_material(i, flat('P_' + n['colors'][slot].lstrip('#'), n['colors'][slot], 0.85))
        c.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        ad = c.get_editor_property('animation_data')
        ad.set_editor_property('anim_to_play', idle); ad.set_editor_property('saved_looping', True); ad.set_editor_property('saved_playing', True)
        ad.set_editor_property('saved_position', (n['i'] * 0.37) % 2.0)
        c.set_editor_property('animation_data', ad)
        c.set_cast_shadow(False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        a.set_actor_scale3d(unreal.Vector(n['scale'], n['scale'], n['scale']))
        a.set_actor_label('NPC_%02d_%s_%s' % (n['i'], n['role'], n['mode']))
        return a
    for n in P['npcs']:
        if n['lane'] >= 0:
            L = P['lanes'][n['lane']]
            ux, uy = L['ux'], L['uz']; d = L['dir']
            yaw = math.degrees(math.atan2(uy * d, ux * d))
            s = L['s'] * 100; lat = n['lat'] * 100; lon = n['lon'] * 100
            loc = unreal.Vector(L['ax'] * 100 + ux * (s - d * lon) + uy * lat, L['az'] * 100 + uy * (s - d * lon) - ux * lat, 0)
            w = ell.spawn_actor_from_class(wcls, loc, rot(yaw)); w.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            w.set_actor_label('Walker_%02d' % n['i']); w.set_folder_path('People/Walkers')
            b = body(n, loc, rot(yaw - 90)); b.set_folder_path('People/Walkers')
            b.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            b.attach_to_actor(w, '', KW, KW, KW, False)
            props = {'A': unreal.Vector(L['ax'] * 100, L['az'] * 100, 0), 'U': unreal.Vector(ux, uy, 0), 'Len': L['len'] * 100, 'S': s, 'Dir': float(d),
                     'Speed': L['speed'] * 100, 'V': 0.0, 'Wait': 0.0, 'Lat': lat, 'Lon': lon, 'K': 0.0, 'LaneId': float(L['id']), 'Yaw': yaw,
                     'PlayRate': L['speed'] / 1.4, 'Body': b, 'WalkAnim': walk, 'IdleAnim': idle}
            for k, val in props.items(): w.set_editor_property(k, val)
        else:
            seated = n['mode'] in ('sit', 'bench')
            lean = -0.25 if seated else (0.08 if n['mode'] == 'pray' else 0.0)
            b = body(n, unreal.Vector(n['x'] * 100, n['z'] * 100, -35.0 if seated else 0.0), rot(-math.degrees(n['yaw'] + n['yawOff']), 0, math.degrees(lean)))
            b.set_folder_path('People/Standing')
    log('people', len(P['npcs']))

try:
    T = json.load(open(os.path.join(SRC, 'web', 'traffic.json'))); P = json.load(open(os.path.join(SRC, 'web', 'people.json')))
    step_assets(T)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    step_clear()
    for fn, arg in ((step_vehicles, T), (step_lamps, T), (step_people, P)):
        try: fn(arg)
        except Exception: log(fn.__name__, traceback.format_exc())
    log('saved', ell.save_current_level())
    log('OK')
except Exception:
    log(traceback.format_exc())
