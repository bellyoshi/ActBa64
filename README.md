# ActBa64

[日本語](README.ja.md) | English

ActBa64 is a self-hosting development environment, written in ActiveBasic, that keeps existing ActiveBasic code running on today's systems and takes it further, to Linux, the Mac and the browser.

At its core is a compiler for a large subset of the ActiveBasic language (versions 4.20 / 4.24). It writes 64-bit and 32-bit Windows executables, Linux ELF, macOS Mach-O (work in progress), JavaScript and WebAssembly (the last three for console programs only). An editor, a debugger and a resource compiler come with it, all written in ActiveBasic.

It started as an experiment — "what happens if you build an ActiveBasic look-alike in ActiveBasic?" — and has grown into a self-hosting toolchain that compiles itself, its resource compiler and its own editor.

The goal is to let existing ActiveBasic programs compile and run **without editing the source**. However, ActBa64 is an independent implementation modeled on ActiveBasic and is not fully compatible with it. Some specifications and behaviors may differ; see [Differences from ActiveBasic](docs/different.md).

ActBa64 is an unofficial project and is not affiliated with Discoversoft, the developer of ActiveBasic.

## Features

- **One compiler, several targets.** `actba64.exe` writes a 64-bit Windows PE (PE32+) by default, a 32-bit PE (PE32) with `-actba32`, and an x86-64 Linux ELF with `-linux`. The lexer, parser, AST and IR are shared; only code generation and the file format differ. `-mac` (x86-64) and `-mac-arm64` (Apple silicon) write a macOS Mach-O (work in progress). `-js` and `-wasm` write console programs as JavaScript / WebAssembly.
- **Self-hosting.** The compiler builds itself, and the stage 1 and stage 2 binaries are byte-identical. The Linux build of the compiler also reproduces itself and emits the same PE files as the Windows build.
- **Windows GUI programs.** Win32 API declarations, window classes, menus, dialogs, common dialogs and common controls work. Strings are UTF-8 internally and are converted to UTF-16 at the API boundary, so Japanese text shows correctly. Shift-JIS sources are still accepted.
- **Language.** Classes (`New` / `Delete`, inheritance, `Super`, `Virtual`, `Private` / `Protected`), `Type`, `Enum`, function pointers, `Const` macros, IEEE Double math, file I/O (`Open`, `Input #`, `Print #`, `Field`, `Get #`, `Put #`), `Print Using`, conditional compilation, and more.
- **DLLs and resources.** Build DLLs with `#MODULETYPE=1` and `Function Export`. Embed icons, bitmaps and version information from a `.rc` file with `#resource`, compiled by the bundled `rc.exe`.
- **N88-BASIC.** `#N88BASIC` gives a 640x480 graphics window (`LINE`, `CIRCLE`, `PSET`, `COLOR`, `LOCATE`, `INKEY$`). `-pN88` reads classic N88-BASIC source with optional line numbers and no `Dim`.
- **Linux without libc.** `-linux` writes a static ELF that talks to the kernel directly: console, files, heap, time, command line and child processes. A `Declare` whose `Lib` is a `.so` turns the output into a dynamically linked ELF, so you can call libc or libm.
- **DirectX 11** through COM vtables (DirectX 9 is not supported). See the samples under `src/actba64/samples/dx*`.
- **ProjectEditor.** A 64-bit MDI editor with project (`.pj`) support, compile / run, jump-to-error, find, syntax highlighting, F1 help, and English / Japanese UI.
- **Debugger.** `-debug` writes line and variable info to a `.abdbg` file next to the exe. `abdbg.exe` (also written in ActiveBasic) runs it with breakpoints (conditional too), step over / in / out, a call stack, a variable tree and watch expressions; ProjectEditor drives it with F5 / F9 / F10 / F11. Windows 64-bit and 32-bit exes.
- **Readable diagnostics.** Errors and warnings use the form `error: file(line): message`, and several are reported per run.

## Download

Get the latest build from [GitHub Releases](https://github.com/bellyoshi/ActBa64/releases). Unzip it anywhere and keep the files together:

| File | Purpose |
|---|---|
| `ProjectEditor.exe` | Editor. Calls `actba64.exe` in the same folder |
| `actba64.exe` | Compiler |
| `rc.exe` | Resource compiler. Started by `actba64.exe`. |
| `abdbg.exe` | Debugger. Started by ProjectEditor (F5) |
| `ProjectCmd.exe` | Command-line tool that creates AB4-style projects, generates RAD code and renames symbols. Also used by ProjectEditor |
| `Include\` | Standard headers. Must be in the same folder as `actba64.exe` |
| `help\` | HTML reference opened with F1 |
| `templates\` | Templates for new DirectX 11 projects |
| `actba_lang_ja.csv` | Japanese compiler messages (delete it to get English) |
| `actba64_jsrt.js` | Runtime library that `-js` and `-wasm` embed in their output |
| `ProjectEditor_lang_*.csv`, `keywords.txt`, `setting.ini` | UI languages, highlight keywords, settings |
| `readme.txt` | Readme in Japanese (requirements, install / uninstall, contact) |

### If a blue SmartScreen window appears

The first time you open the program, Windows may show a blue "Windows protected your PC" window. It appears because the ActBa64 executables are not code-signed yet; it does not mean a virus was found. Choose **More info**, then **Run anyway**. Do this only for files you downloaded yourself from a source you trust, such as the Releases page above.

To avoid the window, right-click the zip **before** extracting it, open **Properties** and tick **Unblock**.

Walkthrough with screenshots (in Japanese): [ActBa64 beginner's course, Vol. 2](https://yoshiby2nd.netlify.app/kame/step02/)

## Quick start

`hello.abp`:

```vb
#console
Print "Hello World!"
```

```powershell
actba64 hello.abp -o hello.exe              # 64-bit Windows
actba64 hello.abp -actba32 -o hello32.exe   # 32-bit Windows
actba64 hello.abp -linux -o hello           # x86-64 Linux ELF
```

Or open `ProjectEditor.exe`, type the program and choose Run from the Basic menu.

### Command line

```text
actba64 <src.abp|.pj> [-actba32] [-linux] [-mac] [-mac-arm64] [-js] [-wasm] [-X] [-debug] [-bounds] [-stack <size>] [-sjis] [-pN88] [-pAB2] [-o <out>]
```

| Option | Meaning |
|---|---|
| `-o <out>` | Output path. Required for a `.abp`; optional for a `.pj` that has `#OUTPUT_RELEASE` (relative to the `.pj`) |
| `-actba32` | 32-bit PE instead of 64-bit |
| `-linux` | x86-64 Linux ELF |
| `-mac` | x86-64 macOS Mach-O (work in progress; needs Rosetta 2 on Apple silicon) |
| `-mac-arm64` | arm64 macOS Mach-O for Apple silicon (work in progress) |
| `-js` | JavaScript (console programs only; run it with Node or in the [playground](src/actba64/playground/README.md)) |
| `-wasm` | Same kind of `.js` file as `-js`, with the code as embedded WebAssembly (faster) |
| `-X` | Leave out functions and methods that are never called, and the APIs only they use (Hello World 64-bit: 157 KB → 10 KB). `-linux` always does this |
| `-debug` | Define `_DEBUG` and write the debug info file `.abdbg` |
| `-bounds` | Check array indexes at run time; stop with the file and line when one is out of range |
| `-stack <size>` | Stack size of the `.exe`, such as `16M` (default: 8 MB, or 1 MB with `-actba32`; Windows output only) |
| `-sjis` | Use Shift_JIS strings and call the A version of APIs named without A/W, like AB4 (Windows output only; see [docs/unicode-api.md](docs/unicode-api.md#sjis)) |
| `-pN88` | Read the source as N88-BASIC |
| `-pAB2` | Read the source as ActiveBasic 2.62 |

A project file (`.pj`) lists sources under `#SOURCE` and compiles them as one program. The exit code is non-zero when compilation fails.

## Building from source

Requirements: Windows with PowerShell, and **ActiveBasic 4.20** for the first bootstrap only. WSL is optional and is used for the Linux tests.

1. **stage0**: build `src/actba64/actba64.pj` with ActiveBasic 4.20 and save it as `src\actba64\bin\stage0\actba64.exe` (a 32-bit host).
2. **stage1 / stage2**: stage0 compiles the compiler as a 64-bit program, and that compiler compiles itself again. The two results must be identical.

```powershell
cd src\actba64
.\build.ps1                     # stage0 -> stage1 -> stage2, then compare
cd ..\..
.\release_build.ps1             # bootstrap + rc.exe + ProjectEditor + ProjectCmd + abdbg -> release\
.\release_build.ps1 -SkipSelfHost   # reuse the existing stage2
```

Building ProjectEditor also needs `Callback.wbp` and `MakeWindow.wbp` in `src\projecteditor\` (written by the ActiveBasic RAD). Details and troubleshooting: [docs/build.md](docs/build.md).

## Tests

```powershell
.\check.ps1 unit           # unit tests in src\unittest and src\dbgtest (run before every commit)
.\check.ps1 docs           # relative links and headings in the documentation
.\check.ps1 integration    # compile-and-run tests in src\actba64\test, plus Linux tests and Linux self-hosting under WSL (run before every push)
```

The integration runner can also target another stage or the 32-bit back end:

```powershell
cd src\actba64
.\run_test2.ps1 stage2 -Actba32
.\run_test2.ps1 -IncludeGui     # also run GUI tests (skipped by default)
```

## Repository layout

| Path | Contents |
|---|---|
| `src/actba64` | Compiler: lexer, parser, AST lowering, IR, x64 / x86 code generators, PE and ELF writers. Also `test/` (integration tests), `samples/` and `example/` |
| `src/Include` | Standard headers shared by the compiler and the editor (`default`, `console`, `N88BASIC`, `AB2`, `Forms`, `d3d11`, `linux` and others) |
| `src/rc` | Resource compiler (`rc.exe`) |
| `src/projecteditor` | ProjectEditor source, help and language files |
| `src/abdbg` | Debugger (`abdbg.exe`) and its tests |
| `src/common` | Utilities shared by the compiler and the editor |
| `src/unittest` | Unit tests |
| `src/dbgtest` | Unit tests for the debugger parts of abdbg and ProjectEditor |
| `docs/` | Documentation |

The early prototypes (old assembler / linker) have moved to [bellyoshi/Actba64-prototype](https://github.com/bellyoshi/Actba64-prototype). They are not part of the current toolchain.

## Documentation

The documentation is written in Japanese and is also published at [docs.actba64.com](https://docs.actba64.com).

- [Language reference](docs/language.md)
- [Differences from ActiveBasic](docs/different.md)
- [Known issues](docs/known.md) (behaviors kept from ActiveBasic 4.20)
- [Build and tests](docs/build.md)
- [ProjectEditor](docs/projecteditor.md)
- [Debugger](docs/debugger.md)
- [Character encoding and APIs](docs/unicode-api.md)
- [Porting AB4 code](docs/migrate-ab4.md)
- [String GC design](docs/string-gc.md)
- [Coding conventions](docs/coding.md)
- [Release notes](docs/release-notes.md)
- [TODO](docs/todo.md)

## Status

ActBa64 is under active development. Notable gaps today: DirectX 9, `On Error` / `Resume`, and `MENU` / `DIALOG` in `.rc` files. Under `-linux`, only APIs that have a Linux implementation in `Include\linux` work; the compiler warns about the others.

## License

MIT License. Programs you build with ActBa64 (EXE / DLL) belong to you, and you may distribute them freely, including for commercial use. See [LICENSE](LICENSE) ([日本語訳](docs/license.ja.md)) and [Distribution terms for programs you create](docs/distribution.md). The licenses of PDFium, which earlier versions bundled, are in [licenses/pdfium](licenses/pdfium/README.md).
