import traceback, os, unreal
LOG = os.path.join(os.path.dirname(__file__), 'diag.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); open(LOG, 'w').write('\n'.join(out))
try:
    D = '/Game/Characters/Real'
    hero = unreal.load_asset(D + '/male_adult_04/male_adult_04/SkeletalMeshes/male_adult_04')
    names = [str(n) for n in hero.skeleton.get_reference_pose().get_bone_names()]
    tc = unreal.IKRigController.get_controller(unreal.load_asset(D + '/IK_Bip01'))
    log('chains', [(str(c.chain_name), str(tc.get_retarget_chain_start_bone(c.chain_name)), str(tc.get_retarget_chain_end_bone(c.chain_name))) for c in tc.get_retarget_chains()])
    AL = unreal.AnimationLibrary
    for an in ('MM_Idle_Real', 'MF_Unarmed_Walk_Fwd_Real'):
        a = unreal.load_asset(D + '/Anims/' + an)
        for bn in names:
            if 'Finger' in bn and not bn.endswith('Finger0') and not bn.endswith('Finger1'): continue
            if any(k in bn for k in ('Eye', 'Mouth', 'brow', 'Cheek', 'Lip', 'Jaw', 'Nose', 'Caninus', 'Masseter', 'Tongue')): continue
            t = AL.get_bone_pose_for_frame(a, bn, 0, False)
            g = tc.get_ref_pose_transform_of_bone(bn).translation
            log(an[:8], bn, 'local t %.1f %.1f %.1f s %.2f' % (t.translation.x, t.translation.y, t.translation.z, t.scale3d.x), '| ref global %.0f %.0f %.0f' % (g.x, g.y, g.z))
    log('OK')
except Exception:
    log(traceback.format_exc())
