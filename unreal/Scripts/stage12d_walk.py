# Stage 12d: stop the foot sliding (blend-space speeds match the game's walk 190 / run 650 cm/s),
# smoother turning, and log how the imported materials are built.
import traceback, os, unreal
LOG = os.path.join(os.path.dirname(__file__), 'stage12d.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); open(LOG, 'w').write('\n'.join(out))
try:
    eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; D = '/Game/Characters/Real'
    bs = unreal.load_asset(D + '/Anims/BS_Idle_Walk_Run_Real')
    # authored stride speeds once scaled to this body: walk ~268, jog ~534 cm/s
    WALK, RUN = 190.0, 650.0
    params = list(bs.get_editor_property('blend_parameters'))
    sp = params[1]; sp.set_editor_property('max', RUN); params[1] = sp
    try: bs.set_editor_property('blend_parameters', params)
    except Exception as e: log('params FAILED', repr(e))
    samples = list(bs.get_editor_property('sample_data')); new = []
    for s in samples:
        v = s.get_editor_property('sample_value')
        if abs(v.y - 300) < 1: v.y = WALK; s.set_editor_property('rate_scale', 0.75)
        elif abs(v.y - 600) < 1: v.y = RUN; s.set_editor_property('rate_scale', RUN / 534.0)
        s.set_editor_property('sample_value', v); new.append(s)
    bs.modify(); bs.set_editor_property('sample_data', new)
    for m in ('validate_sample_data', 'resample_data', 'post_edit_change'):
        if hasattr(bs, m):
            try: log(m, getattr(bs, m)())
            except Exception as e: log(m, 'FAILED', repr(e))
    eal.save_loaded_asset(bs, False)
    bs2 = unreal.load_asset(D + '/Anims/BS_Idle_Walk_Run_Real')
    log('speed max', bs2.get_editor_property('blend_parameters')[1].get_editor_property('max'), 'samples', sorted(set((round(s.get_editor_property('sample_value').y), round(s.get_editor_property('rate_scale'), 2)) for s in bs2.get_editor_property('sample_data'))))
    bp = unreal.load_asset('/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter'); cdo = unreal.get_default_object(bp.generated_class())
    cdo.character_movement.set_editor_property('rotation_rate', unreal.Rotator(0, 0, 300))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); eal.save_loaded_asset(bp, False)
    log('rot rate', unreal.get_default_object(bp.generated_class()).character_movement.get_editor_property('rotation_rate').yaw)
    for path in ('/Game/City/Real/v_1990s_sedan', D + '/male_adult_04'):
        for p in eal.list_assets(path, True):
            a = unreal.load_asset(p.split('.')[0])
            if isinstance(a, unreal.MaterialInstanceConstant):
                par = a.get_editor_property('parent')
                log('MI', a.get_name(), 'parent', par.get_path_name() if par else None,
                    'tex', [(str(n), (mel.get_material_instance_texture_parameter_value(a, n).get_name() if mel.get_material_instance_texture_parameter_value(a, n) else None)) for n in mel.get_texture_parameter_names(a)],
                    'vec', [(str(n), mel.get_material_instance_vector_parameter_value(a, n)) for n in mel.get_vector_parameter_names(a)],
                    'sc', [(str(n), round(mel.get_material_instance_scalar_parameter_value(a, n), 2)) for n in mel.get_scalar_parameter_names(a)])
            elif isinstance(a, unreal.Material): log('MAT', a.get_name())
    log('OK')
except Exception:
    log(traceback.format_exc())
