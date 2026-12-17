"""Experimental binary-to-binary translator, restricted instruction subset."""
from .translator import translate, UnsupportedInstruction
__all__ = ["translate", "UnsupportedInstruction"]
