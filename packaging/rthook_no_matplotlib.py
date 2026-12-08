# PyInstaller runtime hook: runs before the app's own code in the packaged build.
#
# mediapipe.tasks.python.vision imports its drawing_utils module, which does `import matplotlib.pyplot` at the
# top, only for plot_landmarks() (a 3-D debug plot Ukiyo never calls). matplotlib is excluded from the build
# (tens of MB plus its own dependencies), so without this every camera session fails with
# "No module named 'matplotlib'". Here a stand-in module satisfies the import; using it raises a clear error.
import sys
import types

try:
    import matplotlib  # noqa: F401   (a real one, if a future build includes it)
except ImportError:
    class _NotBundled(types.ModuleType):
        def __getattr__(self, name):
            if name.startswith("__"):
                raise AttributeError(name)
            raise RuntimeError("matplotlib is not included in the Ukiyo app (only MediaPipe's debug plots use it)")

    _mpl = _NotBundled("matplotlib")
    _mpl.__path__ = []
    _plt = _NotBundled("matplotlib.pyplot")
    _mpl.pyplot = _plt
    sys.modules["matplotlib"] = _mpl
    sys.modules["matplotlib.pyplot"] = _plt
