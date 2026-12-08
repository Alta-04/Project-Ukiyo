"""pycparser 3 no longer has lextab/yacctab, which PyInstaller's own hook still asks for (two warnings each
build). Nothing extra to collect."""
hiddenimports = []
