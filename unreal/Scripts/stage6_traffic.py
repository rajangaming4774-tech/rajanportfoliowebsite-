import unreal, os, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'stage6.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a))
    open(LOG, 'w').write('\n'.join(out))
eal = unreal.EditorAssetLibrary
ell = unreal.EditorLevelLibrary
CITY = (180.0, 2960.0, -1400.0, 2650.0)
SOUTH = (-180.0, 180.0, 3400.0, 5800.0)
# file, loop, start(m), speed(m/s), reverse
VEH = [
    ('veh_bus_a', CITY, 8, 6.5, False),
    ('veh_bus_b', CITY, 90, 6.0, False),
    ('veh_rickshaw', CITY, 50, 6.5, False),
    ('veh_rickshaw', SOUTH, 0, 5.0, True),
    ('veh_car_a', CITY, 30, 7.5, False),
    ('veh_car_b', CITY, 120, 7.0, False),
    ('veh_car_c', SOUTH, 20, 6.0, True),
]
try:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    actors = ell.get_all_level_actors()
    n = 0
    for a in actors:
        fp = str(a.get_folder_path())
        if fp.startswith('Traffic') or fp.startswith('Bounds'):
            ell.destroy_actor(a); n += 1
    log('removed old', n)
    cls = eal.load_blueprint_class('/Game/City/Blueprints/BP_Mover')
    log('class', cls)
    for i, (name, loop, start, speed, rev) in enumerate(VEH):
        meshes = [eal.load_asset(p) for p in eal.list_assets('/Game/City/Web/' + name, True, False)]
        meshes = [m for m in meshes if isinstance(m, unreal.StaticMesh)]
        mv = ell.spawn_actor_from_class(cls, unreal.Vector(loop[1], loop[2], 0), unreal.Rotator(0, 0, 0))
        mv.set_actor_label('Traffic_%d_%s' % (i, name)); mv.set_folder_path('Traffic')
        for k, v in (('X0', loop[0]), ('X1', loop[1]), ('Y0', loop[2]), ('Y1', loop[3]),
                     ('Speed', (-speed if rev else speed) * 100.0), ('S', start * 100.0),
                     ('YawExtra', 180.0 if rev else 0.0)):
            mv.set_editor_property(k, float(v))
        mv.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        for m in meshes:
            a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(loop[1], loop[2], 0), unreal.Rotator(0, 0, -90))
            c = a.static_mesh_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_static_mesh(m)
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            a.set_actor_label('Traffic_%d_%s' % (i, m.get_name())); a.set_folder_path('Traffic/' + mv.get_actor_label())
            a.attach_to_actor(mv, '', unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
        log('vehicle', name, 'meshes', len(meshes), 'rot', mv.get_actor_rotation())
    # invisible boundary walls: web x -70..54, z -125..66
    cube = eal.load_asset('/Engine/BasicShapes/Cube')
    X0, X1, Y0, Y1, H = -7000.0, 5400.0, -12500.0, 6600.0, 3000.0
    walls = [((X0 - 50, (Y0 + Y1) / 2), (1, (Y1 - Y0) / 100 + 2)), ((X1 + 50, (Y0 + Y1) / 2), (1, (Y1 - Y0) / 100 + 2)),
             (((X0 + X1) / 2, Y0 - 50), ((X1 - X0) / 100 + 2, 1)), (((X0 + X1) / 2, Y1 + 50), ((X1 - X0) / 100 + 2, 1))]
    for i, ((x, y), (sx, sy)) in enumerate(walls):
        a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, H / 2), unreal.Rotator(0, 0, 0))
        a.static_mesh_component.set_static_mesh(cube)
        a.set_actor_scale3d(unreal.Vector(sx, sy, H / 100))
        a.set_actor_hidden_in_game(True)
        a.static_mesh_component.set_cast_shadow(False)
        a.static_mesh_component.set_visibility(False)
        a.set_actor_label('Bounds_%d' % i); a.set_folder_path('Bounds')
    log('walls ok')
    # sea: extend far side, keep the shore edge
    for a in actors:
        try:
            if a.get_actor_label() == 'Sea':
                o, e = a.get_actor_bounds(False)
                s = a.get_actor_scale3d(); loc = a.get_actor_location()
                near = o.x - e.x
                a.set_actor_scale3d(unreal.Vector(s.x * 5, s.y * 5, s.z))
                a.set_actor_location(unreal.Vector(near + e.x * 5, loc.y, loc.z), False, False)
                log('sea', near, e.x, e.y)
        except Exception as ex:
            pass
    log('saved', ell.save_current_level())
    log('OK')
except Exception:
    log(traceback.format_exc())
