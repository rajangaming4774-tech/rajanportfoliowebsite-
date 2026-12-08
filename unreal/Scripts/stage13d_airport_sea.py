# Stage 13d: realistic airport surfaces (glass, tiles, panels, signs) and an animated sea with waves and shore foam.
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage13d.log'); out = []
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
MP = unreal.MaterialProperty
def new_mat(name):
    full = MATS + '/' + name
    if eal.does_asset_exist(full): eal.delete_asset(full)
    return tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in kw.items(): e.set_editor_property(k, v)
    return e
def custom(m, x, y, code, inputs, otype=unreal.CustomMaterialOutputType.CMOT_FLOAT4):
    e = ex(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=otype)
    arr = []
    for n in inputs:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); arr.append(ci)
    e.set_editor_property('inputs', arr); return e
def sp(m, name, v, x, y): return ex(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=v)
def mask(m, src, x, y, r=False, g=False, b=False, a=False):
    e = ex(m, unreal.MaterialExpressionComponentMask, x, y, r=r, g=g, b=b, a=a); mel.connect_material_expressions(src, '', e, ''); return e
def binop(m, cls, a, b, x, y):
    e = ex(m, cls, x, y); mel.connect_material_expressions(a, '', e, 'A'); mel.connect_material_expressions(b, '', e, 'B'); return e

SURF = r'''
float up = step(0.7, N.z);
float3 an = abs(N);
float2 uvw = an.x > an.y ? WP.yz : WP.xz;
float2 uv = lerp(uvw / float2(400.0, 300.0), WP.xy / 120.0, up);
float2 f = abs(frac(uv) - 0.5);
float ln = smoothstep(0.488, 0.498, max(f.x, f.y)) * TileOn;
float2 id = floor(uv);
float h = frac(sin(dot(id, float2(127.1, 311.7))) * 43758.5453);
float n = sin(WP.x * 0.011 + sin(WP.y * 0.007) * 2.0) * sin(WP.y * 0.013 + sin(WP.z * 0.009) * 2.0) * 0.5 + 0.5;
float n2 = sin(WP.x * 0.083 + WP.z * 0.05) * sin(WP.y * 0.071 - WP.z * 0.04) * 0.5 + 0.5;
float mult = 1.0 - ln * 0.35 + (h - 0.5) * 0.06 * TileOn + (n - 0.5) * Noise + (n2 - 0.5) * Noise * 0.5;
float rough = ln * 0.3 - up * Gloss + (n - 0.5) * 0.12;
return float4(mult, mult, mult, rough);
'''
SEA_N = r'''
float2 p = WP.xy * 0.01;
float t = T;
float2 g = float2(0.0, 0.0);
float2 d; float w; float a;
d = float2(-0.95, 0.31); w = 0.55; a = 0.060; g += d * (a * w * cos(dot(p, d) * w + t * 1.10));
d = float2(-0.80, -0.60); w = 0.93; a = 0.035; g += d * (a * w * cos(dot(p, d) * w + t * 1.45));
d = float2(-0.60, 0.80); w = 1.70; a = 0.020; g += d * (a * w * cos(dot(p, d) * w + t * 1.90));
d = float2(0.35, 0.94); w = 3.10; a = 0.012; g += d * (a * w * cos(dot(p, d) * w + t * 2.60));
d = float2(-0.99, -0.10); w = 5.30; a = 0.007; g += d * (a * w * cos(dot(p, d) * w + t * 3.40));
d = float2(-0.50, -0.86); w = 8.70; a = 0.004; g += d * (a * w * cos(dot(p, d) * w + t * 4.30));
float far = saturate(1.0 - (WP.x - Shore) / 60000.0);
return normalize(float3(-g * (1.4 * far + 0.25), 1.0));
'''
SEA_C = r'''
float d = WP.x - Shore;
float t = T;
float wob = sin(WP.y * 0.0031 + t * 0.7) * 60.0 + sin(WP.y * 0.0113 - t * 0.5) * 25.0;
float lap = 260.0 + 140.0 * sin(t * 0.9 + WP.y * 0.0017) + wob;
float edge = saturate(1.0 - d / max(lap, 1.0));
float ph = (d + wob) / 1100.0 + t * 0.16;
float band = pow(saturate(sin(ph * 6.2832) * 0.5 + 0.5), 14.0) * saturate(1.0 - d / 7000.0) * saturate(d / 300.0);
float sp = sin(WP.x * 0.021 + WP.y * 0.017 + t) * sin(WP.y * 0.029 - WP.x * 0.013 - t * 1.3) * 0.5 + 0.5;
float foam = saturate(edge * 0.9 + band * (0.55 + 0.45 * sp));
float depth = saturate(d / 16000.0);
float3 c = lerp(float3(0.045, 0.34, 0.36), float3(0.006, 0.06, 0.12), pow(depth, 0.6));
c = lerp(c, float3(0.9, 0.93, 0.93), foam);
return float4(c, foam);
'''
try:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    # ---- shared surface material
    m = new_mat('M_Surface'); m.set_editor_property('two_sided', True)
    wp = ex(m, unreal.MaterialExpressionWorldPosition, -900, 0); vn = ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 150)
    cu = custom(m, -600, 0, SURF, ['WP', 'N', 'TileOn', 'Noise', 'Gloss'])
    mel.connect_material_expressions(wp, '', cu, 'WP'); mel.connect_material_expressions(vn, '', cu, 'N')
    for i, (n, v) in enumerate((('TileOn', 1.0), ('Noise', 0.08), ('Gloss', 0.0))): mel.connect_material_expressions(sp(m, n, v, -900, 300 + i * 90), '', cu, n)
    col = ex(m, unreal.MaterialExpressionVectorParameter, -600, -250, parameter_name='Color', default_value=unreal.LinearColor(0.5, 0.5, 0.5, 1))
    rgb = mask(m, cu, -350, 0, r=True, g=True, b=True); al = mask(m, cu, -350, 120, a=True)
    bc = binop(m, unreal.MaterialExpressionMultiply, col, rgb, -150, -150); mel.connect_material_property(bc, '', MP.MP_BASE_COLOR)
    ro = binop(m, unreal.MaterialExpressionAdd, sp(m, 'Roughness', 0.8, -350, 250), al, -150, 150)
    sat = ex(m, unreal.MaterialExpressionSaturate, 0, 150); mel.connect_material_expressions(ro, '', sat, ''); mel.connect_material_property(sat, '', MP.MP_ROUGHNESS)
    mel.connect_material_property(sp(m, 'Metallic', 0.0, -150, 320), '', MP.MP_METALLIC)
    mel.recompile_material(m); eal.save_loaded_asset(m, False); surf = m; log('M_Surface ok')
    # ---- glass
    g = new_mat('M_AirGlass'); g.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT); g.set_editor_property('two_sided', True)
    for k, v in (('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING), ('screen_space_reflections', True)):
        try: g.set_editor_property(k, v)
        except Exception as e: log('glass prop', k, repr(e)[:120])
    mel.connect_material_property(ex(g, unreal.MaterialExpressionConstant3Vector, -400, 0, constant=unreal.LinearColor(0.015, 0.05, 0.065, 1)), '', MP.MP_BASE_COLOR)
    mel.connect_material_property(ex(g, unreal.MaterialExpressionConstant, -400, 150, r=0.85), '', MP.MP_METALLIC)
    mel.connect_material_property(ex(g, unreal.MaterialExpressionConstant, -400, 230, r=0.06), '', MP.MP_ROUGHNESS)
    fr = ex(g, unreal.MaterialExpressionFresnel, -600, 330, exponent=3.0, base_reflect_fraction=0.0)
    lp = ex(g, unreal.MaterialExpressionLinearInterpolate, -350, 330, const_a=0.5, const_b=0.95); mel.connect_material_expressions(fr, '', lp, 'Alpha'); mel.connect_material_property(lp, '', MP.MP_OPACITY)
    mel.recompile_material(g); eal.save_loaded_asset(g, False); log('M_AirGlass ok')
    # ---- sea
    s = new_mat('M_Sea')
    wp = ex(s, unreal.MaterialExpressionWorldPosition, -900, 0); tm = ex(s, unreal.MaterialExpressionTime, -900, 150); sh = sp(s, 'Shore', 4800.0, -900, 250)
    cn = custom(s, -600, 0, SEA_N, ['WP', 'T', 'Shore'], unreal.CustomMaterialOutputType.CMOT_FLOAT3); cc = custom(s, -600, 300, SEA_C, ['WP', 'T', 'Shore'])
    for c in (cn, cc):
        mel.connect_material_expressions(wp, '', c, 'WP'); mel.connect_material_expressions(tm, '', c, 'T'); mel.connect_material_expressions(sh, '', c, 'Shore')
    mel.connect_material_property(cn, '', MP.MP_NORMAL)
    mel.connect_material_property(mask(s, cc, -350, 300, r=True, g=True, b=True), '', MP.MP_BASE_COLOR)
    fo = mask(s, cc, -350, 420, a=True); rl = ex(s, unreal.MaterialExpressionLinearInterpolate, -150, 420, const_a=0.06, const_b=0.75); mel.connect_material_expressions(fo, '', rl, 'Alpha'); mel.connect_material_property(rl, '', MP.MP_ROUGHNESS)
    mel.recompile_material(s); eal.save_loaded_asset(s, False); log('M_Sea ok')
    # ---- assign
    FLOOR_GLOSS = {'e5e2dd': 0.45, 'cecbc7': 0.4, 'f1f0ec': 0.4, 'f3f1ec': 0.4, 'f7f7f3': 0.2}
    NOTILE = {'adc48e': 0.3, 'f9e261': 0.05, '73b895': 0.05, 'dde1e5': 0.04, '5d95c5': 0.04, '768e9b': 0.04, 'fafcfd': 0.04, '505050': 0.1, '818186': 0.14, 'bcbdc0': 0.12}
    n = 0
    for a in ell.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor): continue
        c = a.static_mesh_component; mesh = c.static_mesh
        if a.get_actor_label() == 'Sea': c.set_material(0, s); log('sea material set'); continue
        if not mesh or '/airport/' not in mesh.get_path_name(): continue
        key = mesh.get_name().split('_'); hx, rough, metal, op, emis = key[2], int(key[3]) / 100.0, int(key[4]) / 100.0, key[5], key[6]
        if op.startswith('T'): c.set_material(0, g); n += 1; continue
        if emis[-2:] != '10' and emis != '00000010': continue     # glowing parts stay as they are
        name = 'MI_Air_' + hx; full = MATS + '/' + name
        mi = unreal.load_asset(full) if eal.does_asset_exist(full) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, surf); mel.set_material_instance_vector_parameter_value(mi, 'Color', srgb(hx))
        for k, v in (('Roughness', rough), ('Metallic', metal), ('TileOn', 0.0 if hx in NOTILE else 1.0), ('Noise', NOTILE.get(hx, 0.07)), ('Gloss', FLOOR_GLOSS.get(hx, 0.0))): mel.set_material_instance_scalar_parameter_value(mi, k, v)
        eal.save_loaded_asset(mi, False); c.set_material(0, mi); n += 1
    log('airport parts re-surfaced', n)
    # ---- signs
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('AirportSigns'): ell.destroy_actor(a)
    def sign(text, x, y, z, size, colour, label):
        t = ell.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x, y, z), rot(90)); tc = t.text_render
        tc.set_text(text); tc.set_world_size(size); tc.set_text_render_color(colour)
        tc.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER); tc.set_vertical_alignment(unreal.VerticalTextAligment.EVRTA_TEXT_BOTTOM)
        t.set_actor_label(label); t.set_folder_path('AirportSigns')
    sign('CHENNAI INTERNATIONAL AIRPORT', 800, -3440, 1460, 230, unreal.Color(20, 60, 140, 255), 'Sign_Airport')
    sign('DEPARTURES', -700, -3440, 1180, 90, unreal.Color(255, 255, 255, 255), 'Sign_Departures')
    sign('ARRIVALS', 2300, -3440, 1180, 90, unreal.Color(255, 255, 255, 255), 'Sign_Arrivals')
    log('saved', ell.save_current_level()); log('OK')
except Exception:
    log(traceback.format_exc())
