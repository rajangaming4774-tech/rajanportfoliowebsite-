# Stage 12e: swap the realistic vehicles and people into the level (traffic, ride auto, pedestrians, outfits).
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage12e.log'); out = []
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
REAL = os.path.join(SRC, 'real'); VR = '/Game/City/Real'; CR = '/Game/Characters/Real'
def imp(filename, dest):
    t = unreal.AssetImportTask(); t.filename = filename; t.destination_path = dest; t.automated = True; t.save = True; t.replace_existing = True
    tools.import_asset_tasks([t])
def texture(name, dest):
    full = dest + '/' + name
    if not eal.does_asset_exist(full): imp(os.path.join(REAL, 'tex', 'out', name + '.png'), dest)
    return unreal.load_asset(full)
def variant(src_mi, texname, dest):
    full = dest + '/MI_' + texname
    mi = unreal.load_asset(full) if eal.does_asset_exist(full) else eal.duplicate_asset(src_mi.get_path_name().split('.')[0], full)
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColorTexture', texture(texname, dest)); eal.save_loaded_asset(mi, False)
    return mi
def person(name): return unreal.load_asset('%s/%s/%s/SkeletalMeshes/%s' % (CR, name, name, name))
def no_nanite(m):
    ns = m.get_editor_property('nanite_settings')
    if ns.enabled: ns.enabled = False; m.modify(); m.set_editor_property('nanite_settings', ns); eal.save_loaded_asset(m, False)

VEH = {'body_bus_a': ('v_city_bus', 'T_bus_red'), 'body_bus_b': ('v_city_bus', 'T_bus_blue'), 'body_rickshaw': ('v_tuk_tuk', 'T_tuk_yellow'),
       'body_car_a': ('v_1990s_sedan', 'T_sedan_silver'), 'body_car_b': ('v_1990s_hatchback', 'T_hatch_red'), 'body_car_c': ('v_1990s_compact_car', 'T_compact_taxi')}
PAINT = {'T_bus_red': '#8a8f96', 'T_bus_blue': '#8a8f96', 'T_tuk_yellow': '#f2bd0e'}
_model = {}
def model(folder):
    if folder in _model: return _model[folder]
    ms = assets_in(VR + '/' + folder, unreal.StaticMesh); wheels = []; parts = []
    lo = [1e9, 1e9, 1e9]; hi = [-1e9, -1e9, -1e9]
    for m in ms:
        b = m.get_bounds(); o, e = b.origin, b.box_extent
        for i, (c, x) in enumerate(((o.x, e.x), (o.y, e.y), (o.z, e.z))): lo[i] = min(lo[i], c - x); hi[i] = max(hi[i], c + x)
        (wheels if '_wheel_' in m.get_name() else parts).append((m, o, e))
    yF = max(o.y for m, o, e in wheels); yR = min(o.y for m, o, e in wheels)
    body_mi = [sm.material_interface for m, o, e in parts for sm in m.static_materials if str(sm.material_slot_name).endswith('_body_pbr')][0]
    _model[folder] = dict(wheels=wheels, parts=parts, lo=lo, hi=hi, yF=yF, wb=yF - yR, body_mi=body_mi)
    return _model[folder]
def dress(actor, mesh, body_mat, paint):
    c = actor.static_mesh_component
    for i, sm in enumerate(mesh.static_materials):
        slot = str(sm.material_slot_name)
        if slot.endswith('_body_pbr'): c.set_material(i, body_mat)
        elif '_paint_' in slot and paint: c.set_material(i, flat('Paint_' + paint.lstrip('#'), paint, 0.45))
def seated(name):
    dest = CR + '/Seated/' + name
    if not assets_in(dest, unreal.StaticMesh):
        imp(os.path.join(REAL, 'seated', name + '.glb'), dest)
        who = '_'.join(name.split('_')[1:4]); orig = {a.get_name(): a for a in assets_in(CR + '/' + who, unreal.MaterialInstanceConstant)}
        for m in assets_in(dest, unreal.StaticMesh):
            no_nanite(m)
            for i, sm in enumerate(m.static_materials):
                o = orig.get(str(sm.material_slot_name)) or orig.get(sm.material_interface.get_name() if sm.material_interface else '')
                if o: m.set_material(i, o)
            eal.save_loaded_asset(m, False)
        for p in eal.list_assets(dest, True):   # drop the duplicate textures/materials the import made
            a = unreal.load_asset(p.split('.')[0])
            if a and not isinstance(a, unreal.StaticMesh): eal.delete_asset(p.split('.')[0])
    ms = assets_in(dest, unreal.StaticMesh); log('seated', name, len(ms), [str(s.material_interface.get_path_name()) for s in ms[0].static_materials][:1])
    return ms[0]

def step_clear():
    n = 0
    for a in ell.get_all_level_actors():
        fp = str(a.get_folder_path())
        if fp.startswith('Traffic') or fp.startswith('People'): ell.destroy_actor(a); n += 1
    log('cleared', n)

def build_vehicle_parts(folder, texname, loc, yaw, s, owner, sub, label, pivot_for):
    M = model(folder); f = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
    body_mat = variant(M['body_mi'], texname, VR + '/Mats'); paint = PAINT.get(texname)
    for m, o, e in M['parts']:
        a = sma(m, loc, rot(yaw - 90)); a.set_actor_scale3d(unreal.Vector(s, s, s)); dress(a, m, body_mat, paint)
        a.set_actor_label(label + '_' + m.get_name()); a.set_folder_path(sub); a.attach_to_actor(owner, '', KW, KW, KW, False)
    for wi, (m, o, e) in enumerate(M['wheels']):
        wl = unreal.Vector(loc.x + f[0] * s * o.y + f[1] * s * o.x, loc.y + f[1] * s * o.y - f[0] * s * o.x, loc.z + s * o.z)
        piv = pivot_for(wi, wl, s * e.z, o.y > 0)
        a = sma(m, loc, rot(yaw - 90)); a.set_actor_scale3d(unreal.Vector(s, s, s)); dress(a, m, body_mat, paint)
        a.set_actor_label('%s_Wheel%d_Mesh' % (label, wi)); a.set_folder_path(sub); a.attach_to_actor(piv, '', KW, KW, KW, False)
    return M

def seat_person(mesh, loc, yaw, fwd, up, owner, sub, label, scale=1.0):
    f = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
    a = sma(mesh, unreal.Vector(loc.x + f[0] * fwd, loc.y + f[1] * fwd, loc.z + up), rot(yaw - 90), True, False, False)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale)); a.set_actor_label(label); a.set_folder_path(sub); a.attach_to_actor(owner, '', KW, KW, KW, False)
    return a

def step_vehicles(T):
    vcls = eal.load_blueprint_class(BPS + '/BP_Vehicle'); wcls = eal.load_blueprint_class(BPS + '/BP_Wheel'); cube = unreal.load_asset('/Engine/BasicShapes/Cube')
    driver = seated('sit_male_adult_14_driver'); made = []
    for vi, v in enumerate(T['vehicles']):
        folder, texname = VEH[v['mesh']]; M = model(folder)
        s = max(0.85, min(1.1, v['wheelbase'] * 100.0 / M['wb'])); fz = s * M['yF']; wb = s * M['wb']
        n = v['n']; pts = [unreal.Vector(v['pts'][2 * i] * 100, v['pts'][2 * i + 1] * 100, 0) for i in range(n)]
        step = v['step'] * 100; d0 = v['start'] * 100
        i0 = int(d0 / step) % n; pa = pts[i0]; pb = pts[(i0 + 1) % n]
        fx, fy = pb.x - pa.x, pb.y - pa.y; l = math.hypot(fx, fy) or 1; fx /= l; fy /= l
        t = d0 / step - int(d0 / step)
        front = unreal.Vector(pa.x + (pb.x - pa.x) * t, pa.y + (pb.y - pa.y) * t, 0)
        yaw = math.degrees(math.atan2(fy, fx)); loc = unreal.Vector(front.x - fx * fz, front.y - fy * fz, 0)
        mv = ell.spawn_actor_from_class(vcls, loc, rot(yaw))
        label = 'Veh_%d_%s' % (vi, v['mesh'][5:]); mv.set_actor_label(label); mv.set_folder_path('Traffic')
        mv.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        ents = v['entries'] or [{'s': 0, 'offset': 0, 'ns': True}]; ahead = s * (M['hi'][1] - M['yF']); nxt = 0
        for k, e in enumerate(ents):
            if e['s'] * 100 > d0 + ahead: nxt = k; break
        props = {'Pts': pts, 'Lim': [x * 100 for x in v['lim']], 'StepLen': step, 'Total': v['total'] * 100, 'NF': float(n),
                 'D': d0, 'V': v['cruise'] * 60.0, 'Accel': v['accel'] * 100, 'Brake': v['brake'] * 100, 'FrontZ': fz, 'Wheelbase': wb,
                 'Ahead': ahead, 'Behind': s * (M['yF'] - M['lo'][1]), 'HalfWidth': s * M['hi'][0],
                 'EntS': [e['s'] * 100 for e in ents], 'EntOff': [float(e['offset']) for e in ents], 'EntNS': [bool(e['ns']) for e in ents],
                 'HasSignals': bool(v['entries']), 'NextEnt': nxt, 'Rear': unreal.Vector(front.x - fx * wb, front.y - fy * wb, 0)}
        for k, val in props.items(): mv.set_editor_property(k, val)
        sub = 'Traffic/' + label
        def pivot_for(wi, wl, radius, is_front):
            piv = ell.spawn_actor_from_class(wcls, wl, rot(yaw)); piv.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            piv.set_actor_label('%s_Wheel%d' % (label, wi)); piv.set_folder_path(sub)
            piv.set_editor_property('Vehicle', mv); piv.set_editor_property('Radius', radius); piv.set_editor_property('IsFront', is_front)
            piv.attach_to_actor(mv, '', KW, KW, KW, False); return piv
        build_vehicle_parts(folder, texname, loc, yaw, s, mv, sub, label, pivot_for)
        ln = s * (M['hi'][1] - M['lo'][1]); cy = s * (M['hi'][1] + M['lo'][1]) / 2; hz = s * M['hi'][2]
        c = sma(cube, unreal.Vector(loc.x + fx * cy, loc.y + fy * cy, hz / 2), rot(yaw), True, True, False)
        c.set_actor_scale3d(unreal.Vector(ln / 100, 2 * s * M['hi'][0] / 100, hz / 100)); c.set_actor_hidden_in_game(True)
        c.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
        c.set_actor_label(label + '_Collision'); c.set_folder_path(sub); c.attach_to_actor(mv, '', KW, KW, KW, False)
        if folder == 'v_tuk_tuk': seat_person(driver, loc, yaw, s * TUK_DRIVER[0], s * TUK_DRIVER[1], mv, sub, label + '_Driver', 0.92)
        log('veh', label, folder, 'scale %.2f len %.0f wb %.0f fz %.0f' % (s, ln, wb, fz))
        made.append((v, mv))
    lanes = {}
    for v, mv in made: lanes.setdefault((v['loop'], v['dir']), []).append((v['start'], mv))
    for key, lst in lanes.items():
        lst.sort(key=lambda x: x[0])
        for i, (s_, mv) in enumerate(lst): mv.set_editor_property('Lead', lst[(i + 1) % len(lst)][1])
    log('vehicles', len(made))
TUK_DRIVER = (20.0, 62.0); TUK_PASSENGER = (-58.0, 62.0)   # forward offset from the model origin, seat height (cm, unscaled)

def step_ride_auto():
    auto = [a for a in ell.get_all_level_actors() if a.get_actor_label() == 'RideAuto'][0]
    loc = auto.get_actor_location(); yaw = auto.get_actor_rotation().yaw; log('ride auto at', loc.x, loc.y, loc.z, yaw)
    pivots = {}; proot = None; n = 0
    for a in ell.get_all_level_actors():
        if not str(a.get_folder_path()).startswith('AutoRide'): continue
        lb = a.get_actor_label()
        if lb == 'RideAuto': continue
        if lb == 'RideAuto_Passenger': proot = a
        elif lb in ('RideAuto_Wheel0', 'RideAuto_Wheel1', 'RideAuto_Wheel2'): pivots[lb] = a
        else: ell.destroy_actor(a); n += 1
    log('ride auto old parts removed', n, 'pivots', sorted(pivots))
    s = 1.044; f = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw))); M = model('v_tuk_tuk')
    shift = 115.0 - s * M['yF']; base = unreal.Vector(loc.x + f[0] * shift, loc.y + f[1] * shift, loc.z); free = dict(pivots)
    def pivot_for(wi, wl, radius, is_front):
        k = min(free, key=lambda k: (free[k].get_actor_location() - wl).length()); piv = free.pop(k); piv.set_actor_location(wl, False, False); return piv
    build_vehicle_parts('v_tuk_tuk', 'T_tuk_yellow', base, yaw, s, auto, 'AutoRide/Parts', 'RideAuto', pivot_for)
    seat_person(seated('sit_male_adult_14_driver'), base, yaw, s * TUK_DRIVER[0], s * TUK_DRIVER[1], auto, 'AutoRide/Parts', 'RideAuto_Driver', 0.92)
    p = seat_person(seated('sit_male_adult_04_chair'), base, yaw, s * TUK_PASSENGER[0], s * TUK_PASSENGER[1], proot, 'AutoRide/Parts', 'Passenger_Rajan', 0.9)
    proot.set_actor_location(p.get_actor_location(), False, False)

MEN = ['male_adult_01', 'male_adult_08', 'male_adult_09', 'male_adult_15', 'male_adult_17', 'male_adult_14']
WOMEN = ['female_adult_03', 'female_adult_05', 'female_adult_08', 'female_adult_11', 'female_adult_14']
SIT = {('m', 'bench'): ['sit_male_adult_08_chair'], ('f', 'bench'): ['sit_female_adult_05_chair'],
       ('m', 'sit'): ['sit_male_adult_01_floor', 'sit_male_adult_09_floor'], ('f', 'sit'): ['sit_female_adult_11_floor', 'sit_female_adult_03_floor']}
def step_people(P):
    walk = unreal.load_asset(CR + '/Anims/MF_Unarmed_Walk_Fwd_Real'); idle = unreal.load_asset(CR + '/Anims/MM_Idle_Real')
    wcls = eal.load_blueprint_class(BPS + '/BP_Walker'); cnt = {'m': 0, 'f': 0, 'sm': 0, 'sf': 0}
    def pick(n):
        g = 'f' if 'woman' in n['model'] else 'm'; lst = WOMEN if g == 'f' else MEN
        if n['role'] == 'child': name = 'male_adult_17' if g == 'm' else 'female_adult_08'
        else: name = lst[cnt[g] % len(lst)]; cnt[g] += 1
        return g, name
    def body(n, loc, r):
        g, name = pick(n); mesh = person(name)
        a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, loc, r); c = a.skeletal_mesh_component
        c.set_skeletal_mesh_asset(mesh)
        c.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        ad = c.get_editor_property('animation_data')
        ad.set_editor_property('anim_to_play', idle); ad.set_editor_property('saved_looping', True); ad.set_editor_property('saved_playing', True)
        ad.set_editor_property('saved_position', (n['i'] * 0.37) % 2.0); c.set_editor_property('animation_data', ad)
        c.set_cast_shadow(False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        sc = n['scale'] * 0.95; a.set_actor_scale3d(unreal.Vector(sc, sc, sc))
        a.set_actor_label('NPC_%02d_%s_%s_%s' % (n['i'], n['role'], n['mode'], name)); return a, sc
    for n in P['npcs']:
        if n['lane'] >= 0:
            L = P['lanes'][n['lane']]; ux, uy = L['ux'], L['uz']; d = L['dir']
            yaw = math.degrees(math.atan2(uy * d, ux * d)); s = L['s'] * 100; lat = n['lat'] * 100; lon = n['lon'] * 100
            loc = unreal.Vector(L['ax'] * 100 + ux * (s - d * lon) + uy * lat, L['az'] * 100 + uy * (s - d * lon) - ux * lat, 0)
            w = ell.spawn_actor_from_class(wcls, loc, rot(yaw)); w.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            w.set_actor_label('Walker_%02d' % n['i']); w.set_folder_path('People/Walkers')
            b, sc = body(n, loc, rot(yaw - 90)); b.set_folder_path('People/Walkers'); b.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            b.attach_to_actor(w, '', KW, KW, KW, False)
            props = {'A': unreal.Vector(L['ax'] * 100, L['az'] * 100, 0), 'U': unreal.Vector(ux, uy, 0), 'Len': L['len'] * 100, 'S': s, 'Dir': float(d),
                     'Speed': L['speed'] * 100, 'V': 0.0, 'Wait': 0.0, 'Lat': lat, 'Lon': lon, 'K': 0.0, 'LaneId': float(L['id']), 'Yaw': yaw,
                     'PlayRate': L['speed'] * 100 / (282.0 * sc), 'Body': b, 'WalkAnim': walk, 'IdleAnim': idle}
            for k, val in props.items(): w.set_editor_property(k, val)
        elif n['mode'] in ('sit', 'bench'):
            g = 'f' if 'woman' in n['model'] else 'm'; lst = SIT[(g, n['mode'])]; name = lst[cnt['s' + g] % len(lst)]; cnt['s' + g] += 1
            sc = (0.72 if n['role'] == 'child' else 1.0) * 0.95; z = 46.0 * sc if n['mode'] == 'bench' else 3.0
            a = sma(seated(name), unreal.Vector(n['x'] * 100, n['z'] * 100, z), rot(-math.degrees(n['yaw'] + n['yawOff'])), False, False, False)
            a.set_actor_scale3d(unreal.Vector(sc, sc, sc)); a.set_actor_label('NPC_%02d_%s_%s' % (n['i'], n['role'], n['mode'])); a.set_folder_path('People/Seated')
        else:
            lean = 0.08 if n['mode'] == 'pray' else 0.0
            b, sc = body(n, unreal.Vector(n['x'] * 100, n['z'] * 100, 0.0), rot(-math.degrees(n['yaw'] + n['yawOff']), 0, math.degrees(lean)))
            b.set_folder_path('People/Standing')
    log('people', len(P['npcs']), cnt)

def step_outfit():
    src = [a for a in assets_in(CR + '/male_adult_04', unreal.MaterialInstanceConstant) if a.get_name() == 'm006_body'][0]
    mats = [src, variant(src, 'T_rajan_casual', CR + '/Outfits'), variant(src, 'T_rajan_formal', CR + '/Outfits')]
    o = [a for a in ell.get_all_level_actors() if a.get_actor_label() == 'Outfit'][0]
    o.set_editor_property('SlotNames', ['m006_body']); o.set_editor_property('Mats', mats); log('outfit', [m.get_name() for m in mats])

try:
    T = json.load(open(os.path.join(SRC, 'web', 'traffic.json'))); P = json.load(open(os.path.join(SRC, 'web', 'people.json')))
    for f in sorted(os.listdir(os.path.join(REAL, 'seated'))): seated(f[:-4])
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    step_clear()
    for fn, arg in ((step_vehicles, T), (step_ride_auto, None), (step_people, P), (step_outfit, None)):
        try: fn(arg) if arg is not None else fn()
        except Exception: log(fn.__name__, traceback.format_exc())
    log('saved', ell.save_current_level())
    log('OK')
except Exception:
    log(traceback.format_exc())
