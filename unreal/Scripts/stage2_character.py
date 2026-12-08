# Stage 2: playable third-person character (Unreal's standard mannequin + animations).
import traceback, os, unreal
LOG = os.path.join(os.path.dirname(__file__), 'stage2.log'); out = []
try:
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    ar.scan_paths_synchronous(['/Game/Characters', '/Game/Input', '/Game/ThirdPerson'], True)
    eal = unreal.EditorAssetLibrary
    out.append('assets: %d' % len(eal.list_assets('/Game/Characters', True)))
    gm = unreal.load_asset('/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode')
    out.append('gm: %s' % gm)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    out.append('world: %s' % world.get_name())
    ws = world.get_world_settings()
    ws.set_editor_property('default_game_mode', gm.generated_class())
    # Sprint action on Left Shift (same as the web game)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    if not eal.does_asset_exist('/Game/Input/Actions/IA_Sprint'):
        ia = tools.create_asset('IA_Sprint', '/Game/Input/Actions', unreal.InputAction, None)
        eal.save_loaded_asset(ia)
    ia = unreal.load_asset('/Game/Input/Actions/IA_Sprint')
    imc = unreal.load_asset('/Game/Input/IMC_Default')
    have = [m.get_editor_property('action') for m in imc.get_editor_property('mappings')] if hasattr(imc, 'get_editor_property') else []
    try:
        have = [m.get_editor_property('action') for m in imc.get_editor_property('mappings')]
    except Exception:
        have = []
    if ia not in have:
        k = unreal.Key(); k.set_editor_property('key_name', 'LeftShift')
        imc.map_key(ia, k)
        eal.save_loaded_asset(imc)
        out.append('sprint mapped')
    unreal.EditorLevelLibrary.save_current_level()
    out.append('OK')
except Exception:
    out.append(traceback.format_exc())
open(LOG, 'w').write('\n'.join(out))
