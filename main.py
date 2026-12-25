from __future__ import annotations

import sys, traceback, ctypes, ctypes.util, os, shutil, subprocess, tempfile
from argparse import ArgumentParser
from pathlib import Path
from ctypes import CFUNCTYPE, c_int

from lexer import Lexer
from parser import parser
from compiler import compiler
from AST import (program, functionstatement, blocktstatement, Identifierliteral,
                 returnstatement, integerliteral, importstatement,
                 structdeclaration, externfunctionstatement)
from errors import print_errors

from llvmlite import ir
import llvmlite.binding as llvm


def run() -> int:
    ap = ArgumentParser(description="unistackLang v0.0.1-alpha")
    ap.add_argument("file_path", type=str)
    ap.add_argument("-l", "--emit-ir", action="store_true")
    args = ap.parse_args()

    try:
        code = Path(args.file_path).read_text(encoding="utf-8")

        p = parser(lexar=Lexer(source=code))
        prog: program = p.parse_program()
        if p.errors:
            print_errors(p.errors, code, file_name=args.file_path)
            return 1

        entry = next((s for s in prog.statements
                      if isinstance(s, functionstatement)
                      and not s.is_prototype
                      and s.name.value in ("main", "رئيسية")), None)

        top = [s for s in prog.statements if not isinstance(
            s, (functionstatement, importstatement, structdeclaration, externfunctionstatement))]

        if top:
            if entry is None:
                entry = functionstatement(
                    parameters=[], name=Identifierliteral(value="main"),
                    return_type="int",
                    body=blocktstatement(statements=top + [
                        returnstatement(return_value=integerliteral(value=0))]))
                prog.statements.append(entry)
            else:
                entry.body.statements = top + entry.body.statements
            prog.statements = [s for s in prog.statements if isinstance(
                s, (functionstatement, importstatement, structdeclaration, externfunctionstatement))]
        elif entry is None:
            print(f"no entry point in `{args.file_path}`", file=sys.stderr)
            return 1

        c = compiler()
        c.compile(node=prog)
        module: ir.Module = c.module
        module.triple = llvm.get_default_triple()

        if args.emit_ir:
            Path("ir.ll").write_text(str(module), encoding="utf-8")

        if c.errors:
            print_errors(c.errors, code, file_name=args.file_path)
            return 1

        llvm.initialize_native_target()
        llvm.initialize_native_asmprinter()

        c_runtime = (ctypes.util.find_msvcrt() or "msvcrt.dll" if os.name == "nt"
                     else ctypes.util.find_library("c") or
                     ("/usr/lib/libSystem.B.dylib" if sys.platform == "darwin" else "libc.so.6"))
        llvm.load_library_permanently(c_runtime)
        loaded = [ctypes.CDLL(c_runtime)]

        for lib in sorted(c.native_libraries):
            llvm.load_library_permanently(lib)
            loaded.append(ctypes.CDLL(lib))

        if c.needs_runtime:
            src = Path(__file__).resolve().parent / "library" / "unistack_runtime" / "runtime.c"
            cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang") or shutil.which("cc")
            if not cc:
                raise RuntimeError("no C compiler found for runtime")
            out = Path(tempfile.mkdtemp(prefix="unistack-")) / (
                "unistack_runtime.dll" if os.name == "nt"
                else "libunistack_runtime.dylib" if sys.platform == "darwin"
                else "libunistack_runtime.so")
            cmd = [cc, "-O2", "-shared"] + ([] if os.name == "nt" else ["-fPIC"]) + \
                  [str(src), "-o", str(out)] + ([] if sys.platform == "win32" else ["-lm"])
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(r.stderr.strip() or r.stdout.strip())
            llvm.load_library_permanently(str(out))
            loaded.append(ctypes.CDLL(str(out)))

        parsed = llvm.parse_assembly(str(module))
        parsed.verify()
        engine = llvm.create_mcjit_compiler(
            parsed, llvm.Target.from_default_triple().create_target_machine())
        engine.finalize_object()

        addr = engine.get_function_address("main")
        if not addr:
            raise RuntimeError("no `main` symbol produced")
        result = CFUNCTYPE(c_int)(addr)()
        return result

    except SystemExit:
        raise
    except Exception:
        traceback.print_exc(file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(run())