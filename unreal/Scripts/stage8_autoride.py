# Stage 8: the rideable auto (hail with T, pick a destination, ride, drop off).
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage8.log'); out = []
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


def step_auto(T, R):
    name = 'body_ride_auto'
    do_import(os.path.join(SRC, 'web', name + '.glb'), WEB + '/' + name, unreal.StaticMesh)
    for mesh in assets_in(WEB + '/' + name, unreal.StaticMesh):
        for i, sm in enumerate(mesh.static_materials):
            slot = str(sm.material_slot_name); mn = sm.material_interface.get_name() if sm.material_interface else ''
            key = slot if slot.startswith('VC_') else (mn if mn.startswith('VC_') else (mesh.get_name() if mesh.get_name().startswith('VC_') else None))
            if key: mesh.set_material(i, vc_material(key))
        eal.save_loaded_asset(mesh, False)
    log('meshes', len(assets_in(WEB + '/' + name, unreal.StaticMesh)))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    n = 0
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('AutoRide'): ell.destroy_actor(a); n += 1
    log('cleared', n)
    cls = eal.load_blueprint_class(BPS + '/BP_AutoRide')
    cube = unreal.load_asset('/Engine/BasicShapes/Cube'); cyl = unreal.load_asset('/Engine/BasicShapes/Cylinder')
    base = unreal.Vector(0, 0, 0)
    auto = ell.spawn_actor_from_class(cls, base, rot(0)); auto.set_actor_label('RideAuto'); auto.set_folder_path('AutoRide')
    auto.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    def part(a, label, parent):
        a.set_actor_label(label); a.set_folder_path('AutoRide/Parts'); a.attach_to_actor(parent, '', KW, KW, KW, False)
    for m in assets_in(WEB + '/' + name, unreal.StaticMesh):
        part(sma(m, base, rot(-90)), 'RideAuto_' + m.get_name(), auto)
    tyre = flat('Tyre', '#161616', 0.95); hub = flat('Hub', '#b9bec3', 0.35)
    for wi, w in enumerate(T['wheels'][name]):
        wl = unreal.Vector(w['z'] * 100, -w['x'] * 100, w['r'] * 100)
        for nm, mat, rr, ww in (('Tyre', tyre, w['r'], w['w']), ('Hub', hub, w['r'] * 0.55, w['w'] + 0.02)):
            a = sma(cyl, wl, rot(0, 0, 90)); a.set_actor_scale3d(unreal.Vector(rr * 2, rr * 2, ww))
            a.static_mesh_component.set_material(0, mat); part(a, 'RideAuto_Wheel%d_%s' % (wi, nm), auto)
    # blocky seated passenger (Rajan) on the back seat: web local (0, 0.82, -0.55)
    proot = sma(None, unreal.Vector(-55, 0, 82), rot(0)); part(proot, 'RideAuto_Passenger', auto)
    def box(label, x, y, z, sx, sy, sz, col):
        a = sma(cube, unreal.Vector(-55 + x, y, 82 + z), rot(0)); a.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
        a.static_mesh_component.set_material(0, flat('P_' + col.lstrip('#'), col, 0.85)); part(a, 'Passenger_' + label, proot)
    box('Torso', 0, 0, 22, 22, 40, 46, '#f2f2f2')
    box('Head', 2, 0, 58, 22, 22, 24, '#c68a5e')
    box('Hair', 0, 0, 71, 24, 24, 8, '#15110f')
    box('Thighs', 20, 0, -4, 40, 36, 14, '#2b2f3a')
    box('Shins', 38, 0, -26, 13, 34, 36, '#c68a5e')
    box('ArmL', 4, -24, 20, 12, 9, 40, '#c68a5e')
    box('ArmR', 4, 24, 20, 12, 9, 40, '#c68a5e')
    # data
    npts = len(R['pts']) // 2
    chat = ['Hold on tight saar!', "Shortcut theriyum, don't worry!", 'First time in Chennai-aa? Filter coffee try pannunga.',
            "Rajan sir's work-a paakka poreengala? Super choice!", 'Meter podala. Free ride for portfolio visitors.',
            'Marina side traffic-u konjam jaasthi today...', 'Hold on tight saar!']
    ask = '\n'.join('%d  -  %s  (%s)' % (i + 1, z['label'], z['name']) for i, z in enumerate(R['zones'])) + "\n\nT  -  Never mind, I'll walk"
    props = {
        'RPts': [unreal.Vector(R['pts'][2 * i] * 100, R['pts'][2 * i + 1] * 100, 0) for i in range(npts)],
        'RLim': [float(x) * 100 for x in R['lim']],
        'RStart': [int(x) for x in R['rStart']], 'RCount': [int(x) for x in R['rCount']],
        'RLen': [max(0, int(c) - 1) * R['step'] * 100.0 for c in R['rCount']],
        'ES': [float(x) * 100 for x in R['eS']] or [0.0], 'EOff': [float(x) for x in R['eOff']] or [0.0], 'ENS': [bool(x) for x in R['eNS']] or [True],
        'SStart': [int(x) for x in R['sStart']], 'SCount': [int(x) for x in R['sCount']],
        'Nodes': [unreal.Vector(p['x'] * 100, p['z'] * 100, 0) for p in R['nodes']],
        'LandPos': [unreal.Vector(p['x'] * 100, p['z'] * 100, 0) for p in R['land']],
        'LandYaw': [math.degrees(math.atan2(-math.cos(p['yaw']), -math.sin(p['yaw']))) for p in R['land']],
        'DestTitle': ['To %s  -  %s' % (z['label'], z['name']) for z in R['zones']],
        'DestChat': [c + '\n\nSpace  -  skip the ride' for c in chat],
        'AskBody': ask, 'StepLen': R['step'] * 100.0, 'PassengerRoot': proot, 'Phase': 0,
    }
    for k, val in props.items():
        try: auto.set_editor_property(k, val)
        except Exception as e: log('PROP FAIL', k, e)
    log('pts', npts, 'routes', len(R['rStart']), 'sig', len(R['eS']))
    log('ui', [p for p in eal.list_assets('/Game/UI', True)])

try:
    T = json.load(open(os.path.join(SRC, 'web', 'traffic.json'))); R = json.load(open(os.path.join(SRC, 'web', 'ride.json')))
    step_auto(T, R)
    log('saved', ell.save_current_level())
    log('OK')
except Exception:
    log(traceback.format_exc())
