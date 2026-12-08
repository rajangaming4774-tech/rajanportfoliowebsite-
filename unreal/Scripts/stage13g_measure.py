import unreal, os, math, traceback
LOG = os.path.join(os.path.dirname(__file__), 'stage13g_m.log'); open(LOG, 'w').close()
def log(*a):
    with open(LOG, 'a', encoding='utf-8') as f: f.write(' '.join(str(x) for x in a) + '\n')
AL = unreal.AnimationLibrary
try:
    D = '/Game/Characters/Real/Anims'
    idle = unreal.load_asset(D + '/MM_Idle_Real'); walk = unreal.load_asset(D + '/MF_Unarmed_Walk_Fwd_Real')
    sk = idle.get_editor_property('skeleton') if hasattr(idle, 'get_editor_property') else None
    names = AL.get_animation_track_names(idle); log('tracks', len(names), [str(n) for n in names][:70])
    def cs(anim, bone, frame):
        path = AL.find_bone_path_to_root(anim, bone); t = unreal.Transform()
        first = True
        for b in path:
            l = AL.get_bone_pose_for_frame(anim, b, frame, False)
            t = l if first else t.multiply(l) if False else unreal.MathLibrary.compose_transforms(t, l); first = False
        return t
    log('path', [str(x) for x in AL.find_bone_path_to_root(idle, 'bip01-l-foot')])
    for anim in (idle, walk):
        n = AL.get_num_frames(anim); log(anim.get_name(), 'frames', n, 'len', AL.get_sequence_length(anim))
        for fr in (0, n // 4, n // 2):
            out = []
            for b in [str(x) for x in names]:
                lb = b.lower()
                if lb in ('bip01-pelvis','bip01-l-thigh','bip01-l-calf','bip01-l-foot','bip01-l-toe0','bip01-r-thigh','bip01-r-calf','bip01-r-foot','bip01-r-toe0','bip01-spine2','bip01-head'):
                    t = cs(anim, b, fr); p = t.translation; r = t.rotation.rotator(); out.append('%s (%.1f,%.1f,%.1f) r(%.0f,%.0f,%.0f)' % (b, p.x, p.y, p.z, r.roll, r.pitch, r.yaw))
            log(' f', fr, ' | '.join(out))
    for m in unreal.EditorAssetLibrary.list_assets('/Game/City/Real/plane', True, False):
        a = unreal.load_asset(m)
        if isinstance(a, unreal.StaticMesh):
            b = a.get_bounding_box(); log(a.get_name(), [round(v) for v in (b.min.x, b.min.y, b.min.z)], [round(v) for v in (b.max.x, b.max.y, b.max.z)])
    log('OK')
except Exception: log(traceback.format_exc())
