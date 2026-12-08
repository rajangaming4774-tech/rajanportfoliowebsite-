# Stage 13b: natural walk - play the walk cycle at near-real speed (250 cm/s instead of slow-motion 190), ease in and out.
import traceback, os, unreal
LOG = os.path.join(os.path.dirname(__file__), 'stage13b.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); open(LOG, 'w').write('\n'.join(out))
try:
    eal = unreal.EditorAssetLibrary; D = '/Game/Characters/Real'
    bs = unreal.load_asset(D + '/Anims/BS_Idle_Walk_Run_Real'); WALK = 250.0
    params = list(bs.get_editor_property('blend_parameters')); sp = params[1]; sp.set_editor_property('grid_num', 13); params[1] = sp; bs.set_editor_property('blend_parameters', params)
    samples = list(bs.get_editor_property('sample_data')); new = []
    for s in samples:
        v = s.get_editor_property('sample_value')
        if 100 < v.y < 400: v.y = WALK; s.set_editor_property('rate_scale', WALK / 268.0)
        s.set_editor_property('sample_value', v); new.append(s)
    bs.modify(); bs.set_editor_property('sample_data', new)
    try:
        ip = list(bs.get_editor_property('interpolation_param')); p = ip[1]; p.set_editor_property('interpolation_time', 0.25); ip[1] = p
        bs.set_editor_property('interpolation_param', ip); log('interp ok')
    except Exception as e: log('interp FAILED', repr(e)[:200])
    for m in ('validate_sample_data', 'resample_data'):
        if hasattr(bs, m):
            try: getattr(bs, m)()
            except Exception as e: log(m, 'FAILED', repr(e)[:120])
    eal.save_loaded_asset(bs, False)
    bs2 = unreal.load_asset(D + '/Anims/BS_Idle_Walk_Run_Real')
    log('samples', sorted(set((round(s.get_editor_property('sample_value').y), round(s.get_editor_property('rate_scale'), 2)) for s in bs2.get_editor_property('sample_data'))))
    bp = unreal.load_asset('/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter'); cm = unreal.get_default_object(bp.generated_class()).character_movement
    for k, v in (('max_walk_speed', WALK), ('max_acceleration', 1100.0), ('braking_deceleration_walking', 1300.0)): cm.set_editor_property(k, v)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); eal.save_loaded_asset(bp, False)
    cm = unreal.get_default_object(bp.generated_class()).character_movement
    log('mv', cm.get_editor_property('max_walk_speed'), cm.get_editor_property('max_acceleration'), cm.get_editor_property('braking_deceleration_walking')); log('OK')
except Exception:
    log(traceback.format_exc())
