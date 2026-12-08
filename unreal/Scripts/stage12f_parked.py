# Stage 12f: replace the old blocky parked cars and autos with the realistic models.
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage12f.log'); out = []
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


CARS = [('v_1990s_sedan', 'T_sedan_silver', 0.94), ('v_1990s_hatchback', 'T_hatch_red', 1.05), ('v_1990s_suv', 'T_suv_white', 1.0),
        ('v_1990s_hatchback', 'T_hatch_blue', 1.05), ('v_1990s_minivan', 'T_minivan_maroon', 1.0), ('v_1990s_sedan', 'T_sedan_white', 0.94), ('v_1990s_compact_car', 'T_compact_grey', 1.05)]
try:
    PK = json.load(open(os.path.join(REAL, 'parked.json')))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    n = 0
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('Parked'): ell.destroy_actor(a); n += 1; continue
        if isinstance(a, unreal.StaticMeshActor):
            m = a.static_mesh_component.static_mesh
            if m and m.get_path_name().startswith('/Game/City/Web/parked/'): ell.destroy_actor(a); n += 1
    log('old parked actors removed', n)
    cube = unreal.load_asset('/Engine/BasicShapes/Cube'); ci = 0
    for i, v in enumerate(PK):
        yaw = math.degrees(math.atan2(v['fz'], v['fx'])); f = (v['fx'], v['fz'])
        if v['type'] == 'auto': folder, tex, s = 'v_tuk_tuk', 'T_tuk_yellow', 1.044
        elif v['z'] < -30: folder, tex, s = 'v_1990s_compact_car', 'T_compact_taxi', 1.1
        else: folder, tex, s = CARS[ci % len(CARS)]; ci += 1
        M = model(folder); anchor = (M['yF'] - M['wb']) if v['type'] == 'auto' else (M['yF'] - M['wb'] / 2)
        loc = unreal.Vector(v['x'] * 100 - f[0] * s * anchor, v['z'] * 100 - f[1] * s * anchor, 0)
        label = 'Parked_%02d_%s' % (i, folder[2:]); sub = 'Parked/' + label
        ln = s * (M['hi'][1] - M['lo'][1]); cy = s * (M['hi'][1] + M['lo'][1]) / 2; hz = s * M['hi'][2]
        c = sma(cube, unreal.Vector(loc.x + f[0] * cy, loc.y + f[1] * cy, hz / 2), rot(yaw), False, True, False)
        c.set_actor_scale3d(unreal.Vector(ln / 100, 2 * s * M['hi'][0] / 100, hz / 100)); c.set_actor_hidden_in_game(True)
        c.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
        c.set_actor_label(label); c.set_folder_path('Parked')
        build_vehicle_parts(folder, tex, loc, yaw, s, c, sub, label, lambda wi, wl, r, fr: c)
    log('parked placed', len(PK))
    log('saved', ell.save_current_level()); log('OK')
except Exception:
    log(traceback.format_exc())
