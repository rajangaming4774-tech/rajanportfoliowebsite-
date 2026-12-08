# Stage 8b: traffic collision boxes no longer push the follow camera into Rajan.
import unreal, os, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, 'stage8b.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); open(LOG, 'w').write('\n'.join(out))
try:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_ChennaiCity')
    ell = unreal.EditorLevelLibrary; n = 0
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()).startswith('Traffic') and a.get_actor_label().endswith('_Collision'):
            c = a.static_mesh_component
            c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
            n += 1
    log('boxes', n); log('saved', ell.save_current_level()); log('OK')
except Exception:
    log(traceback.format_exc())
