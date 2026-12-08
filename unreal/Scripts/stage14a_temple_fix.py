# Stage 13d: realistic airport surfaces (glass, tiles, panels, signs) and an animated sea with waves and shore foam.
import unreal, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'SourceArt')
LOG = os.path.join(HERE, 'stage14a.log'); out = []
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

WEATHER = r'''
struct TN {
  float h(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) { float3 i = floor(x); float3 f = frac(x); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1, 0, 0)), f.x), lerp(h(i + float3(0, 1, 0)), h(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(h(i + float3(0, 0, 1)), h(i + float3(1, 0, 1)), f.x), lerp(h(i + float3(0, 1, 1)), h(i + float3(1, 1, 1)), f.x), f.y), f.z); }
  float fbm(float3 p) { return n(p) * 0.55 + n(p * 2.13 + 7.1) * 0.3 + n(p * 4.7 + 3.3) * 0.15; }
};
TN t;
float3 p = WP * 0.01;
float3 nn = normalize(N);
float wall = 1.0 - abs(nn.z);
float grain = t.fbm(p * 9.0);
float streak = t.n(float3(p.x * 3.1 + p.y * 2.3, p.y * 3.1 - p.x * 1.7, p.z * 0.33));
float grime = smoothstep(0.42, 0.85, streak) * wall * 0.42;
float under = smoothstep(-0.15, -0.9, nn.z) * 0.4;
float splash = (1.0 - smoothstep(0.0, 2.0, p.z)) * (0.12 + 0.3 * streak) * wall;
float dust = smoothstep(0.55, 0.95, nn.z) * (0.1 + 0.2 * t.n(p * 1.7));
float3 c = C;
float rough = 0.0;
if (Kind < 0.5) {
  float fade = t.fbm(p * 0.55 + 11.0);
  float l = dot(c, float3(0.3, 0.59, 0.11));
  c = lerp(c, l * 1.05 + 0.03, fade * 0.3);
  c *= 0.9 + grain * 0.2;
  float chip = smoothstep(0.74, 0.8, t.fbm(p * 2.6 + 31.0)) * wall;
  c = lerp(c, float3(0.56, 0.5, 0.4), chip * 0.55);
  rough = 0.12 + grain * 0.12;
} else if (Kind < 1.5) {
  float u = abs(nn.x) > abs(nn.y) ? p.y : p.x;
  float row = floor(p.z / 0.45);
  u += fmod(abs(row), 2.0) * 0.45;
  float2 j = abs(float2(frac(u / 0.9), frac(p.z / 0.45)) - 0.5) * 2.0;
  float joint = smoothstep(0.93, 0.985, max(j.x, j.y)) * wall;
  float tint = t.h(float3(floor(u / 0.9), row, 3.0));
  float speck = t.n(p * 34.0);
  c *= 0.8 + tint * 0.22 + speck * 0.16;
  c = lerp(c, c * float3(1.06, 1.0, 0.92), t.fbm(p * 0.8));
  c = lerp(c, c * 0.32, joint);
  rough = 0.05 - speck * 0.12;
} else {
  float2 q = p.xy / 1.1;
  float2 j = abs(frac(q) - 0.5) * 2.0;
  float joint = smoothstep(0.95, 0.99, max(j.x, j.y));
  c *= 0.84 + t.h(float3(floor(q), 9.0)) * 0.18 + grain * 0.12;
  c = lerp(c, c * 0.4, joint);
  c = lerp(c, c * 0.72, smoothstep(0.55, 0.8, t.fbm(p * 0.35 + 5.0)) * 0.6);
  dust = 0.0; splash = 0.0;
}
c = lerp(c, c * float3(0.4, 0.36, 0.32), clamp(grime + under + splash, 0.0, 0.72));
c = lerp(c, float3(0.33, 0.31, 0.27), dust);
return float4(c, rough);
'''
try:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    # 1. one directional light must clearly win forward shading: give each its own priority
    dls = []
    for a in ell.get_all_level_actors():
        if isinstance(a, unreal.DirectionalLight):
            c = a.get_component_by_class(unreal.DirectionalLightComponent); dls.append((c.get_editor_property('intensity'), a.get_actor_label(), c))
    dls.sort(key=lambda x: -x[0])
    for i, (inten, label, c) in enumerate(dls):
        c.set_editor_property('forward_shading_priority', len(dls) - i); log('light', label, inten, 'priority', len(dls) - i)
    # 2. weathered temple
    m = new_mat('M_Weathered'); m.set_editor_property('two_sided', True)
    wp = ex(m, unreal.MaterialExpressionWorldPosition, -900, 0); vn = ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 150)
    col = ex(m, unreal.MaterialExpressionVectorParameter, -900, -250, parameter_name='Color', default_value=unreal.LinearColor(0.5, 0.5, 0.5, 1))
    cu = custom(m, -600, 0, WEATHER, ['WP', 'N', 'C', 'Kind'])
    mel.connect_material_expressions(wp, '', cu, 'WP'); mel.connect_material_expressions(vn, '', cu, 'N'); mel.connect_material_expressions(mask(m, col, -750, -250, r=True, g=True, b=True), '', cu, 'C')
    mel.connect_material_expressions(sp(m, 'Kind', 0.0, -900, 300), '', cu, 'Kind')
    rgb = mask(m, cu, -350, 0, r=True, g=True, b=True); al = mask(m, cu, -350, 120, a=True)
    mel.connect_material_property(rgb, '', MP.MP_BASE_COLOR)
    ro = binop(m, unreal.MaterialExpressionAdd, sp(m, 'Roughness', 0.8, -350, 250), al, -150, 150)
    sat = ex(m, unreal.MaterialExpressionSaturate, 0, 150); mel.connect_material_expressions(ro, '', sat, ''); mel.connect_material_property(sat, '', MP.MP_ROUGHNESS)
    mel.connect_material_property(sp(m, 'Metallic', 0.0, -150, 320), '', MP.MP_METALLIC)
    mel.recompile_material(m); eal.save_loaded_asset(m, False); log('M_Weathered ok')
    STONE = ('b3afaa', '9b9793'); PAVE = ('e5dfd4',); SKIP = ('edd789', 'ffe7bc', 'e1e3e7', '595959', 'ad9073', 'fdcb59', 'f9f8f3', 'ed7c95')
    n = 0
    for a in ell.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor): continue
        c = a.static_mesh_component; mesh = c.static_mesh
        if not mesh or '/temple/' not in mesh.get_path_name(): continue
        key = mesh.get_name().split('_')
        if len(key) < 7 or key[0] != 'C': log('  skip', mesh.get_name()); continue
        hx, rough, metal = key[2], int(key[3]) / 100.0, int(key[4]) / 100.0
        if hx in SKIP or metal > 0.5: continue
        name = 'MI_Temple_' + hx; full = MATS + '/' + name
        mi = unreal.load_asset(full) if eal.does_asset_exist(full) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, m); mel.set_material_instance_vector_parameter_value(mi, 'Color', srgb(hx))
        for k, v in (('Roughness', rough), ('Metallic', metal), ('Kind', 1.0 if hx in STONE else 2.0 if hx in PAVE else 0.0)): mel.set_material_instance_scalar_parameter_value(mi, k, v)
        eal.save_loaded_asset(mi, False); c.set_material(0, mi); n += 1
    log('temple parts weathered', n)
    log('saved', unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()); log('OK')
except Exception: log(traceback.format_exc())
