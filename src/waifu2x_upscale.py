"""waifu2x upscaling: the picture kit's waifu2x (picture_kit/waifu2x.py), under its old name."""
import sys

from picture_kit import waifu2x as _kit

sys.modules[__name__] = _kit
