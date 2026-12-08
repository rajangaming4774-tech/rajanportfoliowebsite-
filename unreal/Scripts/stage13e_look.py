# Stage 13e: calmer mouse look and a visible airport name sign.
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage13e.log'); out = []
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
try:
    for p in eal.list_assets('/Game/Input', True) + eal.list_assets('/Game/ThirdPerson/Input', True):
        a = unreal.load_asset(p.split('.')[0])
        if isinstance(a, unreal.InputAction) and 'look' in a.get_name().lower():
            mods = [m for m in a.get_editor_property('modifiers') if not isinstance(m, unreal.InputModifierScalar)]
            k = 0.4 if 'mouse' in a.get_name().lower() else 0.6
            s = unreal.InputModifierScalar(a); s.set_editor_property('scalar', unreal.Vector(k, k, 1.0)); mods.append(s)
            a.set_editor_property('modifiers', mods); eal.save_loaded_asset(a, False); log('look action', a.get_path_name().split('.')[0], 'scale', k, 'mods', len(mods))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    for a in ell.get_all_level_actors():
        if a.get_actor_label() == 'Sign_Airport':
            a.set_actor_location(unreal.Vector(800, -2890, 2165), False, False); a.text_render.set_world_size(300); a.text_render.set_text_render_color(unreal.Color(15, 45, 120, 255)); log('sign moved')
    log('saved', ell.save_current_level()); log('OK')
except Exception:
    log(traceback.format_exc())
