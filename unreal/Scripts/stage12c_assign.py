# Stage 12c: realistic Rajan on the player character + read the locomotion blend space.
import traceback, os, unreal
LOG = os.path.join(os.path.dirname(__file__), 'stage12c.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); open(LOG, 'w').write('\n'.join(out))
try:
    eal = unreal.EditorAssetLibrary; D = '/Game/Characters/Real'
    hero = unreal.load_asset(D + '/male_adult_04/male_adult_04/SkeletalMeshes/male_adult_04')
    abp = unreal.load_asset(D + '/Anims/ABP_Unarmed_Real')
    log('anims', sorted(p.split('.')[-1] for p in eal.list_assets(D + '/Anims', True)))
    bs = unreal.load_asset(D + '/Anims/BS_Idle_Walk_Run_Real')
    for bp_ in bs.get_editor_property('blend_parameters')[:2]:
        log('axis', bp_.get_editor_property('display_name'), bp_.get_editor_property('min'), bp_.get_editor_property('max'))
    for s in bs.get_editor_property('sample_data'):
        an = s.get_editor_property('animation'); v = s.get_editor_property('sample_value')
        log('sample', an.get_name() if an else None, v.x, v.y, s.get_editor_property('rate_scale'), 'len', an.get_play_length() if an else 0)
    bp = unreal.load_asset('/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter'); cdo = unreal.get_default_object(bp.generated_class())
    comp = cdo.mesh
    comp.set_editor_property('skeletal_mesh_asset', hero); comp.set_editor_property('anim_class', abp.generated_class())
    comp.set_editor_property('relative_location', unreal.Vector(0, 0, -90)); comp.set_editor_property('relative_scale3d', unreal.Vector(0.95, 0.95, 0.95))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); eal.save_loaded_asset(bp, False)
    cdo = unreal.get_default_object(bp.generated_class())
    log('after', cdo.mesh.get_editor_property('skeletal_mesh_asset').get_name(), cdo.mesh.get_editor_property('anim_class').get_name(), cdo.mesh.get_editor_property('relative_scale3d').z)
    log('OK')
except Exception:
    log(traceback.format_exc())
