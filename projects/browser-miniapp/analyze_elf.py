#!/usr/bin/env python3

# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""Analyze device's libquickjs.so ELF structure for unicorn emulation."""
from elftools.elf.elffile import ELFFile
import struct

SO_PATH = r'projects/browser-miniapp\device_libquickjs.so'

with open(SO_PATH, 'rb') as f:
    elf = ELFFile(f)
    print(f"ELF Class: {'ELF32' if elf.elfclass == 32 else 'ELF64'}")
    print(f"Machine: {elf.header['e_machine']}")
    print(f"Entry: 0x{elf.header['e_entry']:x}")

    # List program headers (segments)
    print(f"\n--- Program Headers ({elf.num_segments()}) ---")
    for seg in elf.iter_segments():
        print(f"  Type={seg['p_type']:10s} VAddr=0x{seg['p_vaddr']:08x} "
              f"FileSize={seg['p_filesz']} MemSize={seg['p_memsz']} "
              f"Flags={seg['p_flags']}")

    # List needed libraries
    for seg in elf.iter_segments():
        if seg['p_type'] == 'PT_DYNAMIC':
            from elftools.elf.dynamic import DynamicSection
            for section in elf.iter_sections():
                if section.name == '.dynamic':
                    for tag in section.iter_tags():
                        if tag['d_tag'] == 'DT_NEEDED':
                            print(f"  DT_NEEDED: {tag.needed}")

    # Find exported symbols
    print(f"\n--- Exported Symbols (key functions) ---")
    target_funcs = [
        'JS_NewRuntime', 'JS_NewContext', 'JS_NewContextRaw',
        'JS_Eval', 'JS_WriteObject', 'JS_FreeContext', 'JS_FreeRuntime',
        'JS_SetMemoryLimit', 'JS_SetMaxStackSize',
        'JS_GetException', 'JS_ToCStringLen2', 'JS_FreeCString',
        'JS_FreeValue', 'JS_IsException',
        'JS_AddIntrinsicBaseObjects', 'JS_AddIntrinsicDate',
        'JS_AddIntrinsicEval', 'JS_AddIntrinsicRegExp',
        'JS_AddIntrinsicJSON', 'JS_AddIntrinsicPromise',
        'JS_AddIntrinsicMapSet', 'JS_AddIntrinsicTypedArrays',
        'malloc', 'free', 'realloc', 'memcpy', 'memset',
        'strlen', 'strcmp', 'strncmp', 'strcpy', 'strncpy',
        'memmove', 'memcmp', 'strstr',
    ]

    # Check both .dynsym and .symtab
    for section_name in ['.dynsym', '.symtab']:
        section = elf.get_section_by_name(section_name)
        if section is None:
            continue
        print(f"\n  Section: {section_name} ({section.num_symbols()} symbols)")
        for sym in section.iter_symbols():
            if sym.name in target_funcs:
                st_info_type = sym['st_info']['type']
                print(f"    {sym.name:30s} addr=0x{sym['st_value']:08x} "
                      f"size={sym['st_size']} type={st_info_type}")

    # List PLT entries
    print(f"\n--- PLT Entries ---")
    plt_section = elf.get_section_by_name('.plt')
    if plt_section:
        print(f"  .plt at 0x{plt_section['sh_addr']:08x}, size={plt_section['sh_size']}")
    else:
        print("  No .plt section")

    relplt = elf.get_section_by_name('.rel.plt')
    if relplt:
        print(f"  .rel.plt: {relplt.num_relocations()} relocations")
        for rel in relplt.iter_relocations():
            symtab = elf.get_section(relplt['sh_link'])
            sym = symtab.get_symbol(rel['r_info_sym'])
            if sym.name:
                print(f"    offset=0x{rel['r_offset']:08x} sym={sym.name}")

    # Also check .rela.plt (for ARM with RELA)
    rela_plt = elf.get_section_by_name('.rela.plt')
    if rela_plt:
        print(f"  .rela.plt: {rela_plt.num_relocations()} relocations")

    # Check .got
    got = elf.get_section_by_name('.got')
    if got:
        print(f"\n  .got at 0x{got['sh_addr']:08x}, size={got['sh_size']}")

    # Check sections
    print(f"\n--- Key Sections ---")
    for name in ['.text', '.plt', '.got', '.got.plt', '.rel.plt', '.rodata', '.data', '.bss']:
        sec = elf.get_section_by_name(name)
        if sec:
            print(f"  {name:12s} addr=0x{sec['sh_addr']:08x} size={sec['sh_size']}")
