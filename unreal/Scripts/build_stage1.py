# Stage 1 of the Rajan Portfolio city: the map laid out at the same coordinates as the
# web game (src/world/zones.js). 1 m = 100 UU; web (x, z) -> Unreal (X, Y); height -> Z.
import traceback, os
import unreal

LOG = os.path.join(os.path.dirname(__file__), 'build_stage1.log')
FAB = 'C:/Users/r3705/AppData/Local/Temp/FabLibrary/'
ASPHALT = FAB + 'fc52e5d3-8c95-4e0e-af45-0763cbd3ffd9/asphalt_road_tiggcjdo_2k_ue_mid_extracted/Textures/T_tiggcjdo_2K_%s.png'
PAVE = FAB + '95544273-7917-4ce1-af1b-854b4d687596/concrete_pavement_wjvnbdv_1k_ue_low_extracted/Textures/T_wjvnbdv_1K_%s.jpg'

M = 100.0
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
ell = unreal.EditorLevelLibrary
out = []
def log(s):
    out.append(str(s))

ROADS = [[0, 18, 7, 88], [-17, -16, 98, 7], [31, 8, 6, 120], [-4, 28, 70, 6]]
BOUNDS = dict(minX=-70, maxX=54, minZ=-125, maxZ=66)
BEACH_X, SEA_X = 34, 46
ZONES = [
    ('Chennai Airport', 0, -21), ('Ripon Building - Experience', -49, -24),
    ('Mylapore tea kadai - About', 16, 6), ('Anna Centenary Library - Skills', -24, 24),
    ('OMR IT corridor - Projects', 12, 38), ('Marina lighthouse - Contact', 37, 7),
    ('Airside - Runway view', 44, -110),
]

def import_tex(path, name, kind):
    dest = '/Game/City/Textures'
    full = dest + '/' + name
    if not eal.does_asset_exist(full):
        t = unreal.AssetImportTask()
        t.filename = path; t.destination_path = dest; t.destination_name = name
        t.automated = True; t.save = True; t.replace_existing = True
        tools.import_asset_tasks([t])
    tex = unreal.load_asset(full)
    if kind == 'N':
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property('srgb', False)
    elif kind == 'ORM':
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property('srgb', False)
    eal.save_loaded_asset(tex)
    return tex

def surface_material(name, pattern, tile_m):
    full = '/Game/City/Materials/' + name
    if eal.does_asset_exist(full):
        return unreal.load_asset(full)
    mat = tools.create_asset(name, '/Game/City/Materials', unreal.Material, unreal.MaterialFactoryNew())
    wp = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1100, 0)
    mask = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -900, 0)
    mask.set_editor_property('r', True); mask.set_editor_property('g', True)
    mask.set_editor_property('b', False); mask.set_editor_property('a', False)
    div = mel.create_material_expression(mat, unreal.MaterialExpressionDivide, -700, 0)
    div.set_editor_property('const_b', tile_m * M)
    mel.connect_material_expressions(wp, '', mask, '')
    mel.connect_material_expressions(mask, '', div, 'A')
    def sample(kind, y, stype):
        s = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -450, y)
        s.set_editor_property('texture', import_tex(pattern % kind, 'T_%s_%s' % (name[2:], kind), kind))
        s.set_editor_property('sampler_type', stype)
        mel.connect_material_expressions(div, '', s, 'UVs')
        return s
    b = sample('B', -300, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    n = sample('N', 0, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    o = sample('ORM', 300, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    mel.connect_material_property(b, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(n, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(o, 'R', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(o, 'G', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat

def flat_parent():
    full = '/Game/City/Materials/M_Flat'
    if eal.does_asset_exist(full):
        return unreal.load_asset(full)
    mat = tools.create_asset('M_Flat', '/Game/City/Materials', unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -600, -100)
    c.set_editor_property('parameter_name', 'Color')
    c.set_editor_property('default_value', unreal.LinearColor(0.5, 0.5, 0.5, 1))
    r = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 150)
    r.set_editor_property('parameter_name', 'Roughness'); r.set_editor_property('default_value', 0.8)
    e = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 300)
    e.set_editor_property('parameter_name', 'Emissive'); e.set_editor_property('default_value', 0.0)
    mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, 250)
    mel.connect_material_expressions(c, '', mul, 'A')
    mel.connect_material_expressions(e, '', mul, 'B')
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat

def srgb(h):
    h = h.lstrip('#')
    v = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return unreal.LinearColor(v[0], v[1], v[2], 1)

_flat = {}
def flat(name, colour, rough=0.8, emissive=0.0):
    if name in _flat:
        return _flat[name]
    full = '/Game/City/Materials/MI_' + name
    if eal.does_asset_exist(full):
        mi = unreal.load_asset(full)
    else:
        mi = tools.create_asset('MI_' + name, '/Game/City/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, flat_parent())
    mel.set_material_instance_vector_parameter_value(mi, 'Color', srgb(colour))
    mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
    mel.set_material_instance_scalar_parameter_value(mi, 'Emissive', emissive)
    eal.save_loaded_asset(mi)
    _flat[name] = mi
    return mi

CUBE = '/Engine/BasicShapes/Cube.Cube'
CYL = '/Engine/BasicShapes/Cylinder.Cylinder'

def shape(label, folder, mesh, x, z, y, sx, sz, sy, mat, yaw=0.0, collide=True):
    """x,z = web plan position (m); y = height of the shape's CENTRE (m); sizes in m."""
    a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * M, z * M, y * M), unreal.Rotator(0, yaw, 0))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(mesh))
    c.set_material(0, mat)
    if not collide:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector(sx, sz, sy))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a

def slab(label, folder, x0, x1, z0, z1, top, thick, mat):
    return shape(label, folder, CUBE, (x0 + x1) / 2, (z0 + z1) / 2, top - thick / 2, x1 - x0, z1 - z0, thick, mat)

def block(label, folder, x, z, w, d, h, mat, base=0.0, yaw=0.0):
    return shape(label, folder, CUBE, x, z, base + h / 2, w, d, h, mat, yaw)

def subtract(intervals, a, b):
    res = []
    for s, e in intervals:
        if b <= s or a >= e:
            res.append((s, e))
        else:
            if a > s: res.append((s, a))
            if b < e: res.append((b, e))
    return res

def build():
    ell.new_level('/Game/Maps/L_ChennaiCity')
    asphalt = surface_material('M_Asphalt', ASPHALT, 5.0)
    paving = surface_material('M_Pavement', PAVE, 3.0)

    ground = flat('Ground', '#8f8676', 0.95)
    sand = flat('Sand', '#d9c59a', 0.95)
    sea = flat('Sea', '#1d5f7a', 0.08)
    apron = flat('Apron', '#77787c', 0.85)
    white = flat('White', '#ece7dc', 0.7)
    cream = flat('Cream', '#e0d3b4', 0.75)
    glass = flat('Glass', '#5f86a3', 0.15)
    steel = flat('Steel', '#9aa4ad', 0.4)
    terra = flat('Terracotta', '#b5613c', 0.8)
    ochre = flat('Ochre', '#d3a244', 0.8)
    red = flat('Red', '#b3261e', 0.6)
    wood = flat('Wood', '#6b4a2e', 0.85)
    marker = flat('ZoneMarker', '#ffb347', 0.5, 6.0)

    b = BOUNDS
    # --- ground: land, beach, sea -------------------------------------------------
    slab('Land', 'Ground', b['minX'] - 80, BEACH_X, b['minZ'] - 60, b['maxZ'] + 60, 0.0, 1.0, ground)
    slab('Beach', 'Ground', BEACH_X, SEA_X + 2, b['minZ'] - 60, b['maxZ'] + 60, 0.0, 1.0, sand)
    slab('Sea', 'Ground', SEA_X + 2, SEA_X + 600, b['minZ'] - 300, b['maxZ'] + 300, -0.05, 1.0, sea)
    slab('Airport_Apron', 'Ground', b['minX'], BEACH_X, b['minZ'], -70, 0.02, 0.2, apron)
    slab('Runway', 'Ground', b['minX'] - 60, BEACH_X, -122, -112, 0.03, 0.2, asphalt)

    # --- roads and raised pavements with kerbs --------------------------------------
    rects = []
    for i, (cx, cz, w, l) in enumerate(ROADS):
        x0, x1, z0, z1 = cx - w / 2, cx + w / 2, cz - l / 2, cz + l / 2
        rects.append((x0, x1, z0, z1))
        slab('Road_%d' % i, 'Roads', x0, x1, z0, z1, 0.02, 0.2, asphalt)
    PW, KERB = 2.2, 0.14
    n = 0
    for i, (x0, x1, z0, z1) in enumerate(rects):
        along_z = (z1 - z0) > (x1 - x0)
        for side in (-1, 1):
            if along_z:
                sx0, sx1 = (x0 - PW, x0) if side < 0 else (x1, x1 + PW)
                spans = [(z0, z1)]
                for j, (a0, a1, c0, c1) in enumerate(rects):
                    if j != i and a0 < sx1 and a1 > sx0:
                        spans = subtract(spans, c0, c1)
                for s, e in spans:
                    if e - s > 0.3:
                        slab('Pavement_%d' % n, 'Roads/Pavements', sx0, sx1, s, e, KERB, 0.3, paving); n += 1
            else:
                sz0, sz1 = (z0 - PW, z0) if side < 0 else (z1, z1 + PW)
                spans = [(x0, x1)]
                for j, (a0, a1, c0, c1) in enumerate(rects):
                    if j != i and c0 < sz1 and c1 > sz0:
                        spans = subtract(spans, a0, a1)
                for s, e in spans:
                    if e - s > 0.3:
                        slab('Pavement_%d' % n, 'Roads/Pavements', s, e, sz0, sz1, KERB, 0.3, paving); n += 1

    # --- landmark massing (outlines only; detailed models come in the next stage) ---
    F = 'Landmarks'
    block('Airport_Terminal', F, 8, -56, 56, 24, 16, glass)
    block('Airport_Roof', F, 8, -56, 60, 28, 1.0, steel, base=16)
    block('Airport_Canopy', F, 8, -41, 50, 6, 0.6, steel, base=6)
    block('Ripon_Main', F, -49, -36, 30, 9, 12, white)
    block('Ripon_Tower', F, -49, -36, 5, 5, 28, white)
    shape('Ripon_Dome', F, CYL, -49, -36, 29.5, 4.2, 4.2, 3, white)
    for k, (w, d, h, base, m) in enumerate([(9, 7, 5, 0, cream), (7.4, 5.8, 4, 5, terra), (6, 4.6, 4, 9, ochre), (4.6, 3.6, 3.5, 13, terra), (3.2, 2.6, 2.5, 16.5, ochre)]):
        block('Gopuram_Tier%d' % k, F, 21, 16, w, d, h, m, base=base)
    block('TeaKadai', F, 9, 9, 4, 5, 2.8, wood)
    block('TeaKadai_Roof', F, 9, 9, 5.2, 6.2, 0.25, terra, base=2.8)
    block('Library_Main', F, -24, 11, 24, 12, 11, cream)
    block('Library_Glass', F, -24, 17.2, 14, 0.6, 9, glass)
    for k, (x, z, w, d, h) in enumerate([(4, 51, 9, 10, 30), (15, 53, 11, 10, 37), (26, 51, 9, 10, 24)]):
        block('OMR_Tower%d' % k, F, x, z, w, d, h, glass)
    shape('Lighthouse_Shaft', F, CYL, 43, -1, 11, 3.4, 3.4, 22, white)
    shape('Lighthouse_Band', F, CYL, 43, -1, 14, 3.5, 3.5, 3, red)
    shape('Lighthouse_Lamp', F, CYL, 43, -1, 23.5, 2.4, 2.4, 3, glass)

    # --- portfolio zone markers ------------------------------------------------------
    for name, x, z in ZONES:
        shape('Zone_' + name, 'Zones', CYL, x, z, 0.06, 5.0, 5.0, 0.1, marker, collide=False)
        t = ell.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x * M, z * M, 420), unreal.Rotator(0, -90, 0))
        tc = t.text_render
        tc.set_text(name)
        tc.set_world_size(90)
        tc.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
        tc.set_text_render_color(unreal.Color(255, 210, 140, 255))
        t.set_actor_label('ZoneSign_' + name)
        t.set_folder_path('Zones')

    # --- sky and light -----------------------------------------------------------------
    L = 'Lighting'
    sun = ell.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), unreal.Rotator(0, -38, 205))
    sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=-38, yaw=205), False)
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    sc.set_intensity(8.0)
    sun.set_actor_label('Sun'); sun.set_folder_path(L)
    sky = ell.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 3000), unreal.Rotator())
    kc = sky.get_component_by_class(unreal.SkyLightComponent)
    kc.set_mobility(unreal.ComponentMobility.MOVABLE)
    kc.set_editor_property('real_time_capture', True)
    sky.set_actor_label('SkyLight'); sky.set_folder_path(L)
    for cls, label in ((unreal.SkyAtmosphere, 'SkyAtmosphere'), (unreal.ExponentialHeightFog, 'HeightFog'), (unreal.VolumetricCloud, 'Clouds')):
        a = ell.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator())
        a.set_actor_label(label); a.set_folder_path(L)

    # --- where the player starts (same as the web game's SPAWN), facing south ----------
    ps = ell.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, -16 * M, 110), unreal.Rotator(roll=0, pitch=0, yaw=90))
    ps.set_actor_label('PlayerStart_Airport')

    ell.save_current_level()
    eal.save_directory('/Game/City')
    log('built: %d actors' % len(ell.get_all_level_actors()))

try:
    build()
    log('OK')
except Exception:
    log(traceback.format_exc())
open(LOG, 'w').write('\n'.join(out))
