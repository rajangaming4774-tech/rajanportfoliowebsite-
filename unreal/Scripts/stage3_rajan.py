# Stage 3: bring the web game's Rajan model in and retarget the mannequin animations to him.
import traceback, os, unreal
HERE = os.path.dirname(__file__)
LOG = os.path.join(HERE, 'stage3.log'); out = []
def log(*a): out.append(' '.join(str(x) for x in a))
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
DEST = '/Game/Characters/Rajan'
SRC_MESH = '/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple'

def find(cls):
    for p in eal.list_assets(DEST, True):
        a = unreal.load_asset(p.split('.')[0])
        if isinstance(a, cls): return a
    return None

def step_import():
    if find(unreal.SkeletalMesh): return
    t = unreal.AssetImportTask()
    t.filename = os.path.join(HERE, '..', 'SourceArt', 'Rajan.glb'); t.destination_path = DEST
    t.automated = True; t.save = True; t.replace_existing = True
    tools.import_asset_tasks([t])

def step_rigs(mesh):
    src_mesh = unreal.load_asset(SRC_MESH)
    fac = unreal.IKRigDefinitionFactory()
    def rig(name):
        full = DEST + '/' + name
        return unreal.load_asset(full) if eal.does_asset_exist(full) else tools.create_asset(name, DEST, unreal.IKRigDefinition, fac)
    src = rig('IK_Mannequin'); sc = unreal.IKRigController.get_controller(src)
    sc.set_skeletal_mesh(src_mesh)
    log('auto src', sc.apply_auto_generated_retarget_definition())
    log('src chains', [c.chain_name for c in sc.get_retarget_chains()])
    tgt = rig('IK_Rajan'); tc = unreal.IKRigController.get_controller(tgt)
    tc.set_skeletal_mesh(mesh)
    bones = [str(b) for b in unreal.SkeletalMeshEditorSubsystem.get_default_object().__class__ and []]
    return src, tgt, sc, tc

try:
    step_import()
    mesh = find(unreal.SkeletalMesh)
    log('assets', [p for p in eal.list_assets(DEST, True)])
    log('mesh', mesh)
    b = mesh.get_bounds()
    log('bounds origin', b.origin, 'extent', b.box_extent)
    skel = mesh.skeleton
    ref = skel.get_reference_pose() if hasattr(skel, 'get_reference_pose') else None
    names = [str(n) for n in ref.get_bone_names()] if ref else []
    log('bones', names)
    log('IKRigController', [m for m in dir(unreal.IKRigController) if not m.startswith('_')])
    log('IKRetargeterController', [m for m in dir(unreal.IKRetargeterController) if not m.startswith('_')])
    log('Batch', [m for m in dir(unreal.IKRetargetBatchOperation) if not m.startswith('_')])
    log(unreal.IKRetargetBatchOperation.duplicate_and_retarget.__doc__)
    log(unreal.IKRigController.add_retarget_chain.__doc__)
    log('OK phase 1')
except Exception:
    log(traceback.format_exc())
open(LOG, 'w').write('\n'.join(out))
