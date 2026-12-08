# Launcher: "py import go" in the editor console runs the script named in Scripts/current.txt
import os, sys, unreal
_d = os.path.join(unreal.Paths.project_dir(), 'Scripts')
_p = os.path.join(_d, open(os.path.join(_d, 'current.txt')).read().strip())
exec(compile(open(_p).read(), _p, 'exec'), {'__file__': _p, '__name__': '__main__'})
sys.modules.pop('go', None)
