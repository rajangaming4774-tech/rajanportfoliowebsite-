# Stage 4: bring the web game's real buildings, street furniture and parked vehicles in
# (exported from the running web game as GLBs, baked in world space) and replace the blocks.
import traceback, os, json, unreal
HERE = os.path.dirname(__file__)
LOG = os.path.join(HERE, 'stage4.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a))
    open(LOG, 'w').write('\n'.join(out))
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
ell = unreal.EditorLevelLibrary
SRC = os.path.join(HERE, '..', 'SourceArt', 'web')
DEST = '/Game/City/Web'
MATS = '/Game/City/Materials'
WORLD = ['ripon', 'kadai', 'streetscape', 'roadlines', 'furniture', 'airport', 'temple', 'library', 'omr', 'lighthouse', 'parked']
VEH = ['veh_bus_a', 'veh_bus_b', 'veh_rickshaw', 'veh_car_a', 'veh_car_b', 'veh_car_c']

def vc_parent(name, unlit):
    full = MATS + '/' + name
    if eal.does_asset_exist(full):
        return unreal.load_asset(full)
    mat = tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    vc = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -900, 0)
    g = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 200)
    g.set_editor_property('parameter_name', 'Gamma'); g.set_editor_property('default_value', 2.2)
    p = mel.create_material_expression(mat, unreal.MaterialExpressionPower, -600, 0)
    mel.connect_material_expressions(vc, '', p, 'Base')
    mel.connect_material_expressions(g, '', p, 'Exp')
    if unlit:
        mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
        b = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 250)
        b.set_editor_property('parameter_name', 'Brightness'); b.set_editor_property('default_value', 1.5)
        m = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, 0)
        mel.connect_material_expressions(p, '', m, 'A'); mel.connect_material_expressions(b, '', m, 'B')
        mel.connect_material_property(m, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        r = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 250)
        r.set_editor_property('parameter_name', 'Roughness'); r.set_editor_property('default_value', 0.9)
        me = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 400)
        me.set_editor_property('parameter_name', 'Metallic'); me.set_editor_property('default_value', 0.0)
        mel.connect_material_property(p, '', unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(me, '', unreal.MaterialProperty.MP_METALLIC)
    mat.set_editor_property('two_sided', True)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat

_vc = {}
def vc_material(slot):
    """slot like VC_Glow or VC_Lit_r90_m0"""
    key = slot.split('.')[0]
    if key in _vc: return _vc[key]
    if key.startswith('VC_Glow'):
        m = vc_parent('M_VC_Glow', True)
    else:
        parent = vc_parent('M_VC_Lit', False)
        rough, metal = 0.9, 0.0
        for part in key.split('_'):
            if part.startswith('r') and part[1:].isdigit(): rough = int(part[1:]) / 100.0
            if part.startswith('m') and part[1:].isdigit(): metal = int(part[1:]) / 100.0
        full = MATS + '/MI_' + key
        if eal.does_asset_exist(full):
            m = unreal.load_asset(full)
        else:
            m = tools.create_asset('MI_' + key, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(m, parent)
            mel.set_material_instance_scalar_parameter_value(m, 'Roughness', rough)
            mel.set_material_instance_scalar_parameter_value(m, 'Metallic', metal)
            eal.save_loaded_asset(m)
    _vc[key] = m
    return m

def meshes_in(path):
    res = []
    for p in eal.list_assets(path, True):
        a = unreal.load_asset(p.split('.')[0])
        if isinstance(a, unreal.StaticMesh): res.append(a)
    return res

def do_import(name):
    dest = DEST + '/' + name
    if meshes_in(dest):
        return
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + '.glb'); t.destination_path = dest
    t.automated = True; t.save = True; t.replace_existing = True
    tools.import_asset_tasks([t])

def fix_mesh(mesh):
    info = []
    mats = mesh.static_materials
    for i, sm in enumerate(mats):
        slot = str(sm.material_slot_name)
        mi = sm.material_interface
        mname = mi.get_name() if mi else 'None'
        info.append(slot + '=' + mname)
        key = slot if slot.startswith('VC_') else (mname if mname.startswith('VC_') else (mesh.get_name() if mesh.get_name().startswith('VC_') else None))
        if key:
            mesh.set_material(i, vc_material(key))
    bs = mesh.get_editor_property('body_setup')
    if bs:
        bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(mesh, False)
    return info

try:
    for name in WORLD + VEH:
        do_import(name)
        ms = meshes_in(DEST + '/' + name)
        log('IMPORT', name, len(ms), 'meshes; assets', len(eal.list_assets(DEST + '/' + name, True)))
        for m in ms:
            b = m.get_bounds()
            log('  ', m.get_name(), 'c(%.0f,%.0f,%.0f) e(%.0f,%.0f,%.0f)' % (b.origin.x, b.origin.y, b.origin.z, b.box_extent.x, b.box_extent.y, b.box_extent.z), fix_mesh(m))
    log('PHASE A OK')

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    actors = ell.get_all_level_actors()
    log('level actors', len(actors))
    removed = 0
    for a in actors:
        f = str(a.get_folder_path())
        if f == 'Landmarks' or f.startswith('WebCity'):
            ell.destroy_actor(a); removed += 1
    log('removed', removed)
    n = 0
    for name in WORLD:
        for m in meshes_in(DEST + '/' + name):
            mn = m.get_name()
            if mn.startswith('C_Basic') and '_T' in mn:   # animated steam / fountain puffs in the web game
                continue
            a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
            c = a.static_mesh_component
            c.set_static_mesh(m)
            a.set_actor_label('%s_%s' % (name, mn))
            a.set_folder_path('WebCity/' + name)
            c.set_mobility(unreal.ComponentMobility.STATIC)
            if mn.startswith('VC_Glow') or name == 'roadlines':
                c.set_cast_shadow(False)
            if name == 'roadlines':
                c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            n += 1
    log('spawned', n)
    ell.save_current_level()
    eal.save_directory('/Game/City')
    log('OK')
except Exception:
    log(traceback.format_exc())
