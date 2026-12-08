# Stage 10: outfit switch (Street, Casual, Formal) for Rajan.
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage10.log'); out = []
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

def plaid_material():
    do_import(os.path.join(SRC, 'T_Plaid.png'), MATS + '/Plaid', unreal.Texture2D)
    tex = assets_in(MATS + '/Plaid', unreal.Texture2D)[0]
    tex.set_editor_property('filter', unreal.TextureFilter.TF_BILINEAR); eal.save_loaded_asset(tex)
    full = MATS + '/M_Plaid'
    if eal.does_asset_exist(full): eal.delete_asset(full)
    m = tools.create_asset('M_Plaid', MATS, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('used_with_skeletal_mesh', True); m.set_editor_property('num_customized_u_vs', 8)
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    pos = E(unreal.MaterialExpressionPreSkinnedPosition, -1100, 300)
    def mask(ch, y):
        k = E(unreal.MaterialExpressionComponentMask, -900, y)
        for c in 'rgba': k.set_editor_property(c, c == ch)
        mel.connect_material_expressions(pos, '', k, ''); return k
    mx, my, mz = mask('r', 200), mask('g', 300), mask('b', 400)
    add = E(unreal.MaterialExpressionAdd, -700, 250)
    mel.connect_material_expressions(mx, '', add, 'A'); mel.connect_material_expressions(my, '', add, 'B')
    app = E(unreal.MaterialExpressionAppendVector, -550, 300)
    mel.connect_material_expressions(add, '', app, 'A'); mel.connect_material_expressions(mz, '', app, 'B')
    mul = E(unreal.MaterialExpressionMultiply, -400, 300); mul.set_editor_property('const_b', 0.04)
    mel.connect_material_expressions(app, '', mul, 'A')
    cu = sorted(n for n in dir(unreal.MaterialProperty) if 'CUSTOM' in n); log('enum', cu)
    log('uv', mel.connect_material_property(mul, '', getattr(unreal.MaterialProperty, cu[0])))
    ts = E(unreal.MaterialExpressionTextureSample, -400, 0); ts.set_editor_property('texture', tex); ts.set_editor_property('const_coordinate', 7)
    log('col', mel.connect_material_property(ts, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR))
    r = E(unreal.MaterialExpressionConstant, -400, 150); r.set_editor_property('r', 0.8)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m); eal.save_loaded_asset(m)
    return m

def step_outfit():
    try: plaid = plaid_material()
    except Exception:
        log('plaid failed', traceback.format_exc()); plaid = flat('P_f4f4f1', '#f4f4f1', 0.8)
    C = lambda h: flat('P_' + h.lstrip('#'), h, 0.8)
    hid = hidden_mat(); shades = unreal.load_asset('/Game/Characters/Rajan/Rajan/Materials/Shades')
    slots = ['Tee', 'Print', 'Placket', 'Shorts', 'Legs', 'Shoes', 'Shades']
    mats = [plaid, C('#f2f2ef'), C('#f7f7f5'), C('#9a9fa6'), C('#9a9fa6'), C('#2fd0a8'), shades,
            C('#d3e08f'), C('#e8862a'), C('#d3e08f'), C('#1f2a4a'), C('#8a5a3c'), C('#f1efe9'), hid,
            C('#22365c'), C('#bcd6f3'), C('#2b4370'), C('#262a36'), C('#262a36'), C('#3e2a1c'), hid]
    log('mats', len(mats), [m.get_name() if m else None for m in mats])
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('Outfit'): ell.destroy_actor(a)
    o = ell.spawn_actor_from_class(eal.load_blueprint_class(BPS + '/BP_Outfit'), unreal.Vector(0, 0, 0), rot(0))
    o.set_actor_label('Outfit'); o.set_folder_path('Outfit')
    for k, v in (('SlotNames', slots), ('Mats', mats), ('Idx', 0)):
        try: o.set_editor_property(k, v)
        except Exception as e: log('PROP FAIL', k, e)
    log('saved', ell.save_current_level())

try:
    step_outfit(); log('OK')
except Exception:
    log(traceback.format_exc())
