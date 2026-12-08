# Stage 3b: IK rigs, retargeter, retargeted animations, and Rajan on the player character.
import traceback, os, unreal
LOG = os.path.join(os.path.dirname(__file__), 'stage3b.log'); out = []
def log(*a): out.append(' '.join(str(x) for x in a))
def attempt(label, fn):
    try:
        r = fn(); log(label, '->', r); return r
    except Exception as e:
        log(label, 'FAILED', repr(e)); return None
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
DEST = '/Game/Characters/Rajan'
try:
    rajan = unreal.load_asset(DEST + '/Rajan/SkeletalMeshes/Rajan')
    quinn = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple')
    def make(name, cls, fac):
        full = DEST + '/' + name
        if eal.does_asset_exist(full): return unreal.load_asset(full)
        return tools.create_asset(name, DEST, cls, fac)
    src = make('IK_Mannequin', unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    sc = unreal.IKRigController.get_controller(src)
    sc.set_skeletal_mesh(quinn)
    attempt('auto src', lambda: sc.apply_auto_generated_retarget_definition())
    log('src root', sc.get_retarget_root(), 'chains', [str(c.chain_name) for c in sc.get_retarget_chains()])
    tgt = make('IK_Rajan', unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    tc = unreal.IKRigController.get_controller(tgt)
    tc.set_skeletal_mesh(rajan)
    tc.set_retarget_root('Hips')
    for c in list(tc.get_retarget_chains()): tc.remove_retarget_chain(c.chain_name)
    # Which side is which? After import Rajan's _L bones can sit on the mannequin's right side
    # (mirrored handedness); map chains by where the limbs actually are, not by their names.
    log(tc.get_ref_pose_transform_of_bone.__doc__)
    def gx(ctrl, bone):
        return ctrl.get_ref_pose_transform_of_bone(bone).translation.x
    mx, rx = gx(sc, 'upperarm_l'), gx(tc, 'UpperArm_L')
    swapped = (mx > 0) != (rx > 0)
    log('mannequin upperarm_l x', mx, 'rajan UpperArm_L x', rx, 'swapped', swapped)
    Lb, Rb = ('R', 'L') if swapped else ('L', 'R')
    for name, a, b in [('Spine', 'Spine', 'Spine'), ('Neck', 'Neck', 'Neck'), ('Head', 'Head', 'Head'),
                       ('LeftArm', 'UpperArm_' + Lb, 'Hand_' + Lb), ('RightArm', 'UpperArm_' + Rb, 'Hand_' + Rb),
                       ('LeftLeg', 'UpperLeg_' + Lb, 'Foot_' + Lb), ('RightLeg', 'UpperLeg_' + Rb, 'Foot_' + Rb)]:
        tc.add_retarget_chain(name, a, b, '')
    log('tgt chains', [str(c.chain_name) for c in tc.get_retarget_chains()])
    rtg = make('RTG_Mannequin_Rajan', unreal.IKRetargeter, unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    S, T = unreal.RetargetSourceOrTarget.SOURCE, unreal.RetargetSourceOrTarget.TARGET
    rc.set_ik_rig(S, src); rc.set_ik_rig(T, tgt)
    attempt('remove_all_ops', lambda: rc.remove_all_ops())
    attempt('add_default_ops', lambda: rc.add_default_ops())
    attempt('reset pose', lambda: rc.reset_retarget_pose(rc.get_current_retarget_pose_name(T), [], T))
    attempt('assign', lambda: rc.assign_ik_rig_to_all_ops(S, src))
    attempt('assign', lambda: rc.assign_ik_rig_to_all_ops(T, tgt))
    log(rc.auto_map_chains.__doc__); log(rc.auto_align_all_bones.__doc__)
    attempt('map', lambda: rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True))
    attempt('align', lambda: rc.auto_align_all_bones(T))
    ALL = ['Hips','Spine','Neck','Head','UpperArm_L','LowerArm_L','Hand_L','UpperArm_R','LowerArm_R','Hand_R','UpperLeg_L','LowerLeg_L','Foot_L','UpperLeg_R','LowerLeg_R','Foot_R']
    for bn in ALL:
        attempt('offset ' + bn, lambda bn=bn: rc.get_rotation_offset_for_retarget_pose_bone(bn, T).rotator())
    for bn in ('pelvis','thigh_l','calf_l','foot_l','thigh_r','foot_r','upperarm_l','hand_l'):
        attempt('mq ' + bn, lambda bn=bn: sc.get_ref_pose_transform_of_bone(bn).translation)
    for bn in ('UpperLeg_L','Foot_L','UpperLeg_R','Foot_R'):
        attempt('rj ' + bn, lambda bn=bn: tc.get_ref_pose_transform_of_bone(bn).translation)
    log(rc.auto_align_bones.__doc__); log(rc.reset_retarget_pose.__doc__)
    # legs: Rajan's rest legs already match the mannequin's, so keep them as they are
    attempt('reset legs', lambda: rc.reset_retarget_pose(rc.get_current_retarget_pose_name(T), ['UpperLeg_L','LowerLeg_L','Foot_L','UpperLeg_R','LowerLeg_R','Foot_R','Hips','Spine','Neck','Head'], T))
    for bn in ('UpperLeg_L','UpperLeg_R','UpperArm_L'):
        attempt('offset after ' + bn, lambda bn=bn: rc.get_rotation_offset_for_retarget_pose_bone(bn, T).rotator())
    # Rajan's Hips bone is also his skeleton root, so the Root Motion op would drag his hips
    # to the ground. The animations are in-place, so it is not needed.
    attempt('remove root motion op', lambda: rc.remove_retarget_op(rc.get_index_of_op_by_name('Root Motion')))
    attempt('ops', lambda: [str(rc.get_op_name(i)) for i in range(rc.get_num_retarget_ops())])
    for n in ('Spine', 'Neck', 'Head', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg'):
        attempt('src of ' + n, lambda n=n: rc.get_source_chain(n))
    for a in (src, tgt, rtg): eal.save_loaded_asset(a)
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    abp = ar.get_asset_by_object_path('/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed.ABP_Unarmed')
    new = unreal.IKRetargetBatchOperation.duplicate_and_retarget([abp], quinn, rajan, rtg, '', '', '', '_Rajan', DEST + '/Anims', False, True, True)
    log('retargeted', [str(a.package_name) for a in new])
    new_abp = None
    for a in new:
        if str(a.asset_class_path.asset_name) == 'AnimBlueprint': new_abp = a.get_asset()
    log('new abp', new_abp)
    eal.save_directory(DEST)
    if new_abp:
        bp = unreal.load_asset('/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter')
        cdo = unreal.get_default_object(bp.generated_class())
        comp = cdo.mesh
        log('before', comp.get_editor_property('skeletal_mesh_asset'), comp.get_editor_property('relative_location'), comp.get_editor_property('relative_rotation'))
        comp.set_editor_property('skeletal_mesh_asset', rajan)
        comp.set_editor_property('anim_class', new_abp.generated_class())
        attempt('compile', lambda: unreal.BlueprintEditorLibrary.compile_blueprint(bp))
        eal.save_loaded_asset(bp)
        cdo = unreal.get_default_object(bp.generated_class())
        log('after', cdo.mesh.get_editor_property('skeletal_mesh_asset'), cdo.mesh.get_editor_property('anim_class'))
    log('OK')
except Exception:
    log(traceback.format_exc())
open(LOG, 'w').write('\n'.join(out))
