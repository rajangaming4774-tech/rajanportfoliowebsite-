# Stage 13c: replace the blocky trees and palms with realistic models.
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage13g.log'); out = []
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
import random
REAL = os.path.join(SRC, 'real'); NT = '/Game/City/Web3'; TR = '/Game/City/Real/Trees'
def imp(filename, dest):
    t = unreal.AssetImportTask(); t.filename = filename; t.destination_path = dest; t.automated = True; t.save = True; t.replace_existing = True
    tools.import_asset_tasks([t])
def no_nanite(m):
    ns = m.get_editor_property('nanite_settings')
    if ns.enabled:
        ns.enabled = False; m.set_editor_property('nanite_settings', ns); eal.save_loaded_asset(m, False)
def meshes(path): return assets_in(path, unreal.StaticMesh)
AL = unreal.AnimationLibrary; ML = unreal.MathLibrary
def qx(deg):
    a = math.radians(deg) / 2; return unreal.Quat(math.sin(a), 0.0, 0.0, math.cos(a))
try:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    actors = ell.get_all_level_actors()
    # 1. airport: take the blocky aircraft out of the merged meshes
    NP = json.load(open(os.path.join(REAL, 'noplanes', 'noplanes.json')))
    for hx, info in NP.items():
        new = None
        if info['keep']:
            dest = '/Game/City/Web3/airport_' + hx
            if not meshes(dest): imp(os.path.join(REAL, 'noplanes', 'np_' + hx + '.glb'), dest)
            new = meshes(dest)[0]; no_nanite(new)
        n = 0
        for a in actors:
            if not isinstance(a, unreal.StaticMeshActor): continue
            c = a.static_mesh_component; m = c.static_mesh
            if not m: continue
            pn = m.get_path_name()
            if not ((pn.startswith(WEB + '/airport/') or pn.startswith('/Game/City/Web3/airport_')) and hx in m.get_name()): continue
            if new:
                mat = c.get_material(0); c.set_static_mesh(new); c.set_material(0, mat)
            else:
                c.set_editor_property('visible', False); a.set_actor_hidden_in_game(True); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            n += 1
        log('airport', hx, 'keep', info['keep'], 'actors', n)
    # 2. airliners: two flying, three parked
    PL = '/Game/City/Real/plane'
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('Planes'): ell.destroy_actor(a)
    pbp = unreal.load_asset(BPS + '/BP_Plane'); cls = pbp.generated_class(); parts = meshes(PL); log('plane parts', len(parts))
    for i, (landing, off, loc, yaw) in enumerate(((False, 0.0, unreal.Vector(-14400, -14600, 5), 0.0), (True, 19.0, unreal.Vector(-12000, -15600, 5), 180.0))):
        root = ell.spawn_actor_from_class(cls, loc, rot(yaw)); root.set_actor_label('Plane_%s' % ('Landing' if landing else 'Takeoff')); root.set_folder_path('Planes')
        root.set_editor_property('Landing', landing); root.set_editor_property('Offset', off)
        for m in parts:
            no_nanite(m); pa = sma(m, loc, rot(yaw - 90), True, False, True); pa.set_actor_scale3d(unreal.Vector(1.2, 1.2, 1.2))
            pa.attach_to_actor(root, '', KW, KW, KW, False); pa.set_actor_label('Plane%d_%s' % (i, m.get_name()[:24])); pa.set_folder_path('Planes/Parts')
    cube = unreal.load_asset('/Engine/BasicShapes/Cube')
    for i, (nx, nz, H, s) in enumerate(((-10, -79, 90.0, 0.95), (26, -79, 90.0, 0.95), (-22, -118, 0.0, 0.95))):
        d = (math.cos(math.radians(H)), math.sin(math.radians(H))); loc = unreal.Vector(nx * 100 - d[0] * 1912 * s, nz * 100 - d[1] * 1912 * s, 5)
        for m in parts:
            pa = sma(m, loc, rot(H - 90), False, False, True); pa.set_actor_scale3d(unreal.Vector(s, s, s)); pa.set_actor_label('Parked%d_%s' % (i, m.get_name()[:24])); pa.set_folder_path('Planes/Parked')
        c = sma(cube, unreal.Vector(loc.x, loc.y, 300), rot(H), False, True, False); c.set_actor_scale3d(unreal.Vector(36 * s, 4.2, 6.0)); c.static_mesh_component.set_editor_property('visible', False); c.set_actor_hidden_in_game(True)
        c.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE); c.set_actor_label('ParkedPlane%d_Body' % i); c.set_folder_path('Planes/Collision')
        log('parked plane', i, 'at', round(loc.x), round(loc.y))
    ok = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); log('saved', ok)
    # 3. Rajan (and everyone) stands upright: straighten the torso and bring the back foot in
    D = '/Game/Characters/Real/Anims'
    if not eal.does_asset_exist(D + '/MM_Idle_Real_Orig'): eal.duplicate_asset(D + '/MM_Idle_Real', D + '/MM_Idle_Real_Orig'); eal.save_asset(D + '/MM_Idle_Real_Orig', False)
    src = unreal.load_asset(D + '/MM_Idle_Real_Orig'); idle = unreal.load_asset(D + '/MM_Idle_Real')
    def cs(anim, bone, frame):
        t = None
        for b in AL.find_bone_path_to_root(anim, bone):
            l = AL.get_bone_pose_for_frame(anim, b, frame, False); t = l if t is None else ML.compose_transforms(t, l)
        return t
    nf = AL.get_num_frames(src); nk = nf + 1
    up = ML.quat_rotate_vector(qx(10), unreal.Vector(0, 0, 1)); sg = 1.0 if up.y < 0 else -1.0; log('frames', nf, 'sign', sg, 'test', round(up.y, 3))
    h0 = cs(src, 'bip01-head', 0).translation; s0 = cs(src, 'bip01-spine1', 0).translation
    lean = math.degrees(math.atan2(h0.y - s0.y, h0.z - s0.z)); log('torso lean deg', round(lean, 1))
    EDIT = (('bip01-spine1', 'bip01-spine', sg * (lean - 1.5)), ('bip01-r-thigh', 'bip01-spine', sg * 7.0), ('bip01-r-foot', 'bip01-r-calf', -sg * 7.0))
    ctl = None
    for getter in (lambda: idle.controller, lambda: idle.get_editor_property('controller'), lambda: AL.get_animation_data_controller(idle)):
        try:
            ctl = getter()
            if ctl: break
        except Exception as e: log('  ctl', repr(e)[:90])
    log('controller', ctl)
    ctl.open_bracket(unreal.Text('upright idle'), False)
    for bone, parent, deg in EDIT:
        R = qx(deg); pk, rk, sk = [], [], []
        for f in range(nk):
            fr = min(f, nf); l = AL.get_bone_pose_for_frame(src, bone, fr, False); pr = cs(src, parent, fr).rotation
            q = ML.multiply_quat_quat(pr.inversed(), ML.multiply_quat_quat(R, ML.multiply_quat_quat(pr, l.rotation)))
            pk.append(l.translation); rk.append(q); sk.append(l.scale3d)
        ctl.set_bone_track_keys(bone, pk, rk, sk, False)
    ctl.close_bracket(False); eal.save_loaded_asset(idle, False)
    for b in ('bip01-pelvis', 'bip01-head', 'bip01-l-foot', 'bip01-r-foot', 'bip01-r-toe0'):
        p = cs(idle, b, 0).translation; log('  after', b, round(p.x, 1), round(p.y, 1), round(p.z, 1))
    log('OK')
except Exception: log(traceback.format_exc())
