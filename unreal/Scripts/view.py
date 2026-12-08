import unreal, sys
views = {
  'overview': ((-4500, 9500, 6500), (-28, -64)),
  'street': ((0, -1200, 220), (-4, 90)),
  'beach': ((2600, 3200, 600), (-10, -60)),
}
loc, rot = views[sys.argv[1] if len(sys.argv) > 1 else 'overview']
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=rot[0], yaw=rot[1]))
