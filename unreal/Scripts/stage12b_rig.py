# Stage 12b: IK rig + retargeter for the Rocketbox (Bip01) skeleton, retarget the mannequin
# animation set to it, and put the realistic Rajan (male_adult_04) on the player character.
import traceback, os, unreal
LOG = os.path.join(os.path.dirname(__file__), 'stage12b.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); open(LOG, 'w').write('\n'.join(out))
def attempt(label, fn):
    try:
        r = fn(); log(label, '->', r); return r
    except Exception as e:
        log(label, 'FAILED', repr(e)); return None
eal = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
DEST = '/Game/Characters/Real'
def mesh_of(name): return unreal.load_asset('%s/%s/%s/SkeletalMeshes/%s' % (DEST, name, name, name))
try:
    hero = mesh_of('male_adult_04'); quinn = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple')
    src = unreal.load_asset('/Game/Characters/Rajan/IK_Mannequin'); sc = unreal.IKRigController.get_controller(src)
    def make(name, cls, fac):
        full = DEST + '/' + name
        if eal.does_asset_exist(full):
            a = unreal.load_asset(full)
            if a: return a
        return tools.create_asset(name, DEST, cls, fac)
    tgt = make('IK_Bip01', unreal.IKRigDefinition, unreal.IKRigDefinitionFactory()); tc = unreal.IKRigController.get_controller(tgt)
    tc.set_skeletal_mesh(hero)
    names = [str(n) for n in hero.skeleton.get_reference_pose().get_bone_names()]
    norm = lambda x: ''.join(ch for ch in x.lower() if ch.isalnum())
    look = {norm(n): n for n in names}
    def B(n): return look[norm('Bip01 ' + n)]
    log('bones', len(names), names[:6], 'root ok', tc.set_retarget_root(B('Pelvis')), tc.get_retarget_root())
    for c in list(tc.get_retarget_chains()): tc.remove_retarget_chain(c.chain_name)
    mx = sc.get_ref_pose_transform_of_bone('upperarm_l').translation.x; rx = tc.get_ref_pose_transform_of_bone(B('L UpperArm')).translation.x
    swapped = (mx > 0) != (rx > 0); log('mannequin L x', mx, 'bip L x', rx, 'swapped', swapped)
    for bn in ('Pelvis', 'L UpperArm', 'L Hand', 'L Thigh', 'L Foot', 'Head'):
        log('bip', bn, tc.get_ref_pose_transform_of_bone(B(bn)).translation)
    for bn in ('pelvis', 'upperarm_l', 'hand_l', 'thigh_l', 'foot_l', 'head'):
        log('mq', bn, sc.get_ref_pose_transform_of_bone(bn).translation)
    chains = [('Spine', 'Spine', 'Spine2'), ('Neck', 'Neck', 'Neck'), ('Head', 'Head', 'Head')]
    for side, s in (('Left', 'R' if swapped else 'L'), ('Right', 'L' if swapped else 'R')):
        chains += [(side + 'Clavicle', s + ' Clavicle', s + ' Clavicle'), (side + 'Arm', s + ' UpperArm', s + ' Hand'),
                   (side + 'Leg', s + ' Thigh', s + ' Foot'), (side + 'Foot', s + ' Toe0', s + ' Toe0')]
        for fname, i in (('Thumb', 0), ('Index', 1), ('Middle', 2), ('Ring', 3), ('Pinky', 4)):
            chains.append((side + fname, '%s Finger%d' % (s, i), '%s Finger%d2' % (s, i)))
    for name, a, b in chains:
        r = tc.add_retarget_chain(name, B(a), B(b), '')
        if str(r) != name: log('chain', name, '->', r)
    log('tgt chains', len(tc.get_retarget_chains()))
    rtg = make('RTG_Mannequin_Bip01', unreal.IKRetargeter, unreal.IKRetargetFactory()); rc = unreal.IKRetargeterController.get_controller(rtg)
    S, T = unreal.RetargetSourceOrTarget.SOURCE, unreal.RetargetSourceOrTarget.TARGET
    rc.set_ik_rig(S, src); rc.set_ik_rig(T, tgt)
    attempt('remove_all_ops', lambda: rc.remove_all_ops()); attempt('add_default_ops', lambda: rc.add_default_ops())
    # the pelvis is this skeleton's root bone, so the Root Motion op would drag the hips to the ground
    attempt('remove root motion op', lambda: rc.remove_retarget_op(rc.get_index_of_op_by_name('Root Motion')))
    attempt('assign S', lambda: rc.assign_ik_rig_to_all_ops(S, src)); attempt('assign T', lambda: rc.assign_ik_rig_to_all_ops(T, tgt))
    attempt('map', lambda: rc.auto_map_chains(unreal.AutoMapChainType.EXACT, True))
    attempt('align', lambda: rc.auto_align_all_bones(T))
    for bn in ('L UpperArm', 'L Thigh', 'L Clavicle', 'Spine', 'L Foot'):
        attempt('offset ' + bn, lambda bn=bn: rc.get_rotation_offset_for_retarget_pose_bone(B(bn), T).rotator())
    attempt('ops', lambda: [str(rc.get_op_name(i)) for i in range(rc.get_num_retarget_ops())])
    for n in ('Spine', 'LeftArm', 'LeftLeg', 'LeftClavicle', 'LeftIndex', 'LeftFoot'):
        attempt('src of ' + n, lambda n=n: rc.get_source_chain(n))
    for a in (tgt, rtg): eal.save_loaded_asset(a)
    if eal.does_directory_exist(DEST + '/Anims'): eal.delete_directory(DEST + '/Anims')
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    abp = ar.get_asset_by_object_path('/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed.ABP_Unarmed')
    new = unreal.IKRetargetBatchOperation.duplicate_and_retarget([abp], quinn, hero, rtg, '', '', '', '_Real', DEST + '/Anims', False, True, True)
    log('retargeted', len(new), [str(a.asset_name) for a in new])
    new_abp = None
    for a in new:
        if str(a.asset_class_path.asset_name) == 'AnimBlueprint': new_abp = a.get_asset()
    eal.save_directory(DEST)
    # every other Rocketbox person shares the bone names: let them play the same animations
    hs = hero.skeleton
    for p in eal.list_assets(DEST, True):
        a = unreal.load_asset(p.split('.')[0])
        if isinstance(a, unreal.Skeleton) and a != hs:
            attempt('compat ' + a.get_name(), lambda a=a: (a.add_compatible_skeleton(hs), eal.save_loaded_asset(a))[1])
    bp = unreal.load_asset('/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter'); cdo = unreal.get_default_object(bp.generated_class())
    comp = cdo.mesh; mv = cdo.character_movement
    log('mesh before', comp.get_editor_property('skeletal_mesh_asset').get_name(), comp.get_editor_property('relative_location'), comp.get_editor_property('relative_rotation'), comp.get_editor_property('relative_scale3d'))
    log('capsule', cdo.capsule_component.get_editor_property('capsule_half_height'), cdo.capsule_component.get_editor_property('capsule_radius'))
    for k in ('max_walk_speed', 'max_acceleration', 'braking_deceleration_walking', 'rotation_rate', 'orient_rotation_to_movement', 'use_controller_desired_rotation', 'ground_friction', 'braking_friction_factor', 'min_analog_walk_speed'):
        attempt('mv ' + k, lambda k=k: mv.get_editor_property(k))
    attempt('yaw', lambda: cdo.get_editor_property('use_controller_rotation_yaw'))
    bs = unreal.load_asset(DEST + '/Anims/BS_Idle_Walk_Run_Real')
    if new_abp:
        comp.set_editor_property('skeletal_mesh_asset', hero); comp.set_editor_property('anim_class', new_abp.generated_class())
        unreal.BlueprintEditorLibrary.compile_blueprint(bp); eal.save_loaded_asset(bp, False)
        cdo = unreal.get_default_object(bp.generated_class())
        log('mesh after', cdo.mesh.get_editor_property('skeletal_mesh_asset').get_name(), cdo.mesh.get_editor_property('anim_class'))
    log('OK')
except Exception:
    log(traceback.format_exc())
