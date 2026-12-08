# Stage 13c: replace the blocky trees and palms with realistic models.
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage13f.log'); out = []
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
try:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    T = json.load(open(os.path.join(REAL, 'notrees', 'trees.json')))
    actors = ell.get_all_level_actors()
    for a in actors:
        if str(a.get_folder_path()).startswith('Trees'): ell.destroy_actor(a)
    actors = ell.get_all_level_actors()
    # 1. tree-free copies of the merged meshes
    for name in ('furniture', 'streetscape', 'ripon', 'library'):
        dest = NT + '/' + name
        if not meshes(dest): imp(os.path.join(REAL, 'notrees', 'nt_' + name + '.glb'), dest)
        new = meshes(dest)[0]; no_nanite(new); n = 0
        for a in actors:
            if not isinstance(a, unreal.StaticMeshActor): continue
            c = a.static_mesh_component; m = c.static_mesh
            if m and (m.get_path_name().startswith('/Game/City/Web2/' + name + '/') or (m.get_path_name().startswith(WEB + '/' + name + '/') and m.get_name().startswith('VC_Lit_r90_m0'))):
                mat = c.get_material(0)
                try:
                    new.get_editor_property('body_setup').set_editor_property('collision_trace_flag', m.get_editor_property('body_setup').get_editor_property('collision_trace_flag')); eal.save_loaded_asset(new, False)
                except Exception as e: log('  body', repr(e)[:100])
                c.set_static_mesh(new); c.set_material(0, mat); n += 1
        log(name, 'swapped', n, new.get_path_name().split('.')[0])
    # 2. realistic trees
    TM = {}
    for nm in ('palm-tree', 'maple-tree', 'olive-tree'):
        dest = TR + '/' + nm.replace('-', '_')
        if not meshes(dest): imp(os.path.join(REAL, 'trees', nm + '.glb'), dest)
        m = meshes(dest)[0]; no_nanite(m); b = m.get_bounding_box(); TM[nm] = (m, (b.max.z - b.min.z), b.min.z); log(nm, 'height', round(b.max.z - b.min.z), 'minz', round(b.min.z), 'mats', [str(s.material_slot_name) for s in m.static_materials])
    cyl = unreal.load_asset('/Engine/BasicShapes/Cylinder'); rnd = random.Random(7)
    def plant(nm, x, z, height_cm, label):
        m, h, mz = TM[nm]; s = height_cm / h
        a = sma(m, unreal.Vector(x * 100, z * 100, -mz * s), rot(rnd.uniform(0, 360)), False, False, True); a.set_actor_scale3d(unreal.Vector(s, s, s)); a.set_actor_label(label); a.set_folder_path('Trees')
        c = sma(cyl, unreal.Vector(x * 100, z * 100, 150), rot(), False, True, False); c.set_actor_scale3d(unreal.Vector(0.5, 0.5, 3.0)); c.static_mesh_component.set_editor_property('visible', False); c.set_actor_hidden_in_game(True)
        c.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE); c.set_actor_label(label + '_Trunk'); c.set_folder_path('Trees/Collision')
    for i, p in enumerate(T['palms']): plant('palm-tree', p['x'], p['z'], (p['h'] + 1.2) * 100, 'Palm_%02d' % i)
    for i, t in enumerate(T['trees']): plant('maple-tree' if i % 2 == 0 else 'olive-tree', t['x'], t['z'], 560 * t['s'], 'Tree_%02d' % i)
    log('planted', len(T['palms']), 'palms', len(T['trees']), 'trees')

    # 3. flying airliners: one takes off, one lands, looping
    PL = '/Game/City/Real/plane'
    if not meshes(PL): imp(os.path.join(REAL, 'plane', 'passenger-airplane.glb'), PL)
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('Planes'): ell.destroy_actor(a)
    pbp = unreal.load_asset(BPS + '/BP_Plane')
    for vn in ('Landing', 'Offset'): unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(pbp, vn, True)
    unreal.BlueprintEditorLibrary.compile_blueprint(pbp); eal.save_loaded_asset(pbp, False)
    cls = pbp.generated_class(); parts = meshes(PL); log('plane parts', len(parts))
    for i, (landing, off) in enumerate(((False, 0.0), (True, 19.0))):
        root = ell.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), rot()); root.set_actor_label('Plane_%s' % ('Landing' if landing else 'Takeoff')); root.set_folder_path('Planes')
        root.set_editor_property('Landing', landing); root.set_editor_property('Offset', off)
        for m in parts:
            no_nanite(m); pa = sma(m, unreal.Vector(0, 0, 0), rot(-90), True, False, False); pa.set_actor_scale3d(unreal.Vector(1.2, 1.2, 1.2))
            pa.attach_to_actor(root, '', KW, KW, KW, False); pa.set_actor_label('Plane%d_%s' % (i, m.get_name()[:24])); pa.set_folder_path('Planes/Parts')
    # 4. destination boards on the buses
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('BusBoards'): ell.destroy_actor(a)
    ROUTES = {'Veh_0_bus_a': '21G  BROADWAY', 'Veh_1_bus_b': '29C  BESANT NAGAR'}
    for a in ell.get_all_level_actors():
        fp = str(a.get_folder_path()); key = fp.split('/')[-1]
        if not fp.startswith('Traffic/') or key not in ROUTES or not isinstance(a, unreal.StaticMeshActor): continue
        m = a.static_mesh_component.static_mesh
        if not m or '/v_city_bus/' not in m.get_path_name(): continue
        b = m.get_bounding_box()
        if (b.max.y - b.min.y) < 600: continue      # only the body
        tf = a.get_actor_transform(); yaw = a.get_actor_rotation().yaw
        def board(lx, ly, lz, ryaw, size, label):
            t = ell.spawn_actor_from_class(unreal.TextRenderActor, tf.transform_location(unreal.Vector(lx, ly, lz)), rot(yaw + ryaw)); tc = t.text_render
            tc.set_mobility(unreal.ComponentMobility.MOVABLE); tc.set_text(ROUTES[key]); tc.set_world_size(size); tc.set_text_render_color(unreal.Color(255, 176, 30, 255))
            tc.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER); tc.set_vertical_alignment(unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
            t.attach_to_actor(a, '', KW, KW, KW, False); t.set_actor_label(label); t.set_folder_path('BusBoards')
        zt = b.min.z + (b.max.z - b.min.z) * 0.9
        board(0, b.max.y + 3, zt, 90, 24, key + '_front'); board(0, b.min.y - 3, zt, -90, 22, key + '_rear')
        board(b.max.x + 3, b.max.y * 0.45, zt, 0, 20, key + '_side_a'); board(b.min.x - 3, b.max.y * 0.45, zt, 180, 20, key + '_side_b')
        log('boards on', key, 'body', m.get_name()[:30], [round(b.min.x), round(b.min.y), round(b.min.z)], [round(b.max.x), round(b.max.y), round(b.max.z)])
    log('saved', ell.save_current_level()); log('OK')
except Exception:
    log(traceback.format_exc())
