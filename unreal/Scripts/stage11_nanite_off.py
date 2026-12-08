# Stage 11: turn Nanite off on every static mesh so the full-detail geometry is drawn
# (this laptop cannot run Nanite, so Unreal was showing a heavily simplified fallback).
import unreal, os, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, 'stage11.log'); out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); open(LOG, 'w').write('\n'.join(out))
try:
    eal = unreal.EditorAssetLibrary
    n = 0; total = 0
    for p in eal.list_assets('/Game', True):
        path = p.split('.')[0]
        d = eal.find_asset_data(path)
        if str(d.asset_class_path.asset_name) != 'StaticMesh': continue
        m = unreal.load_asset(path); total += 1
        ns = m.get_editor_property('nanite_settings')
        if ns.enabled:
            tris_before = m.get_num_triangles(0)
            ns.enabled = False
            m.modify(); m.set_editor_property('nanite_settings', ns)
            eal.save_loaded_asset(m, False); n += 1
            log(path.replace('/Game/City/Web/', ''), tris_before, '->', m.get_num_triangles(0))
    log('static meshes', total, 'nanite disabled on', n); log('OK')
except Exception:
    log(traceback.format_exc())
