"""Strict extractor for a minimal subset of Linux x86-64 ELF64 executables.

Extraction is not loading: no relocations, dynamic linking, memory mapping,
syscalls or entry-point invocation. Reject unsupported layouts explicitly.
"""
import struct

class UnsupportedELF(ValueError):
    pass

def extract_entry_code(data: bytes) -> bytes:
    """Extract exactly one executable PT_LOAD segment beginning at e_entry."""
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise UnsupportedELF("not an ELF file")
    if data[4:6] != b"\x02\x01" or data[6] != 1:
        raise UnsupportedELF("requires little-endian ELF64")
    (etype, machine, version, entry, phoff, _shoff, _flags, ehsize,
     phentsize, phnum, _shentsize, _shnum, _shstrndx) = struct.unpack_from("<HHIQQQIHHHHHH", data, 16)
    if etype != 2 or machine != 62 or version != 1:
        raise UnsupportedELF("requires x86-64 ET_EXEC")
    if ehsize != 64 or phentsize != 56 or phnum == 0 or phnum > 256:
        raise UnsupportedELF("invalid program header table")
    if phoff > len(data) or phnum * phentsize > len(data) - phoff:
        raise UnsupportedELF("truncated program header table")
    executable = []
    for i in range(phnum):
        ptype, flags, offset, vaddr, _paddr, filesz, memsz, _align = struct.unpack_from(
            "<IIQQQQQQ", data, phoff + i * phentsize)
        if ptype in (2, 3):  # PT_DYNAMIC, PT_INTERP
            raise UnsupportedELF("dynamic linking unsupported")
        if ptype == 1:
            if filesz > memsz or offset > len(data) or filesz > len(data) - offset:
                raise UnsupportedELF("invalid loadable segment")
            if flags & 1:
                executable.append((offset, vaddr, filesz, memsz))
    if len(executable) != 1:
        raise UnsupportedELF("requires exactly one executable segment")
    offset, vaddr, filesz, memsz = executable[0]
    if not filesz or memsz != filesz or entry != vaddr:
        raise UnsupportedELF("entry must equal segment start; no executable BSS")
    return data[offset:offset + filesz]
