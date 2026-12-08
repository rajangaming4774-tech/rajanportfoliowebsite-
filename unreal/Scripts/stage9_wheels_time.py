# Stage 9: spinning wheels on the ride auto + time of day (morning, day, night).
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage9.log'); out = []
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

def find(label):
    for a in ell.get_all_level_actors():
        if a.get_actor_label() == label: return a
    return None

def step_wheels(T):
    auto = find('RideAuto'); n = 0
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('AutoRide') and '_Wheel' in a.get_actor_label(): ell.destroy_actor(a); n += 1
    log('old wheel parts', n)
    cyl = unreal.load_asset('/Engine/BasicShapes/Cylinder'); tyre = flat('Tyre', '#161616', 0.95); hub = flat('Hub', '#b9bec3', 0.35)
    pivots = []
    for wi, w in enumerate(T['wheels']['body_ride_auto']):
        wl = unreal.Vector(w['z'] * 100, -w['x'] * 100, w['r'] * 100)
        piv = sma(None, wl, rot(0)); piv.set_actor_label('RideAuto_Wheel%d' % wi); piv.set_folder_path('AutoRide/Parts')
        piv.attach_to_actor(auto, '', KW, KW, KW, False); pivots.append(piv)
        for nm, mat, rr, ww in (('Tyre', tyre, w['r'], w['w']), ('Hub', hub, w['r'] * 0.55, w['w'] + 0.02)):
            a = sma(cyl, wl, rot(0, 0, 90)); a.set_actor_scale3d(unreal.Vector(rr * 2, rr * 2, ww))
            a.static_mesh_component.set_material(0, mat)
            a.set_actor_label('RideAuto_Wheel%d_%s' % (wi, nm)); a.set_folder_path('AutoRide/Parts'); a.attach_to_actor(piv, '', KW, KW, KW, False)
    auto.set_editor_property('Wheels', pivots)
    log('wheels', len(pivots))

def step_time():
    n = 0
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('TimeOfDay'): ell.destroy_actor(a); n += 1
    log('cleared', n)
    F = 'TimeOfDay'
    def dl(actor, yaw, pitch, intensity, colour):
        actor.set_actor_rotation(rot(yaw, pitch), False)
        c = actor.get_component_by_class(unreal.DirectionalLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_intensity(intensity); c.set_light_color(srgb(colour))
        return actor
    # web sun positions (x, y, z) -> light travels from there towards the city
    day = dl(find('Sun'), -33.7, -51.3, 8.0, '#fff5e6')
    morning = dl(ell.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3200), rot(0)), -175.2, -10.4, 6.6, '#ffc98a')
    morning.set_actor_label('SunMorning'); morning.set_folder_path(F)
    moon = dl(ell.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3400), rot(0)), 123.7, -44.2, 1.0, '#8fa6d6')
    moon.set_actor_label('Moon'); moon.set_folder_path(F)
    lamps = []
    for i, (x, z) in enumerate([[0, -16], [0, 8], [16, 6], [-24, -14], [31, 2]]):
        a = ell.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x * 100, z * 100, 520), rot(0))
        c = a.get_component_by_class(unreal.PointLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        try: c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
        except Exception as e: log('units', e)
        c.set_intensity(100.0); c.set_light_color(srgb('#ffc983')); c.set_attenuation_radius(2200.0); c.set_cast_shadows(False)
        a.set_actor_label('NightLamp_%d' % i); a.set_folder_path(F + '/NightLamps'); lamps.append(a)
    pp = ell.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), rot(0))
    pp.set_editor_property('unbound', True); pp.set_editor_property('priority', 1.0); pp.set_editor_property('blend_weight', 0.0)
    s = pp.get_editor_property('settings')
    s.set_editor_property('override_auto_exposure_bias', True); s.set_editor_property('auto_exposure_bias', -2.5)
    pp.set_editor_property('settings', s); pp.set_actor_label('PP_Night'); pp.set_folder_path(F)
    tod = ell.spawn_actor_from_class(eal.load_blueprint_class(BPS + '/BP_TimeOfDay'), unreal.Vector(0, 0, 0), rot(0))
    tod.set_actor_label('TimeOfDay'); tod.set_folder_path(F)
    for k, v in (('Lights', [morning, day, moon]), ('NightOnly', lamps), ('PPNight', pp), ('Mode', 0)):
        try: tod.set_editor_property(k, v)
        except Exception as e: log('PROP FAIL', k, e)
    log('time of day ok')

try:
    T = json.load(open(os.path.join(SRC, 'web', 'traffic.json')))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    for fn, args in ((step_wheels, (T,)), (step_time, ())):
        try: fn(*args)
        except Exception: log(fn.__name__, traceback.format_exc())
    log('saved', ell.save_current_level()); log('OK')
except Exception:
    log(traceback.format_exc())
