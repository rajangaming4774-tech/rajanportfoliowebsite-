# Stage 3c: put the Rajan mesh and his retargeted animation blueprint on the player character.
import traceback, os, unreal
LOG = os.path.join(os.path.dirname(__file__), 'stage3c.log'); out = []
def log(*a): out.append(' '.join(str(x) for x in a))
try:
    eal = unreal.EditorAssetLibrary
    rajan = unreal.load_asset('/Game/Characters/Rajan/Rajan/SkeletalMeshes/Rajan')
    abp = unreal.load_asset('/Game/Characters/Rajan/Anims/ABP_Unarmed_Rajan')
    bp = unreal.load_asset('/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter')
    cdo = unreal.get_default_object(bp.generated_class())
    comp = cdo.mesh
    log('before', comp.get_editor_property('skeletal_mesh_asset'), comp.get_editor_property('relative_location'), comp.get_editor_property('relative_rotation'))
    comp.set_editor_property('skeletal_mesh_asset', rajan)
    comp.set_editor_property('anim_class', abp.generated_class())
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, False)
    cdo = unreal.get_default_object(bp.generated_class())
    log('after', cdo.mesh.get_editor_property('skeletal_mesh_asset'), cdo.mesh.get_editor_property('anim_class'))
    log('OK')
except Exception:
    log(traceback.format_exc())
open(LOG, 'w').write('\n'.join(out))
