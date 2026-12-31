"""Static context evidence for the registered pyproject-hooks snapshot."""

DEV = (
    (
        "PD01",
        "definition",
        "Where is the SubprocessRunner protocol defined, and why is its package-level "
        "export only visible to type checkers?",
        (
            ("src/pyproject_hooks/_impl.py", 16, "SubprocessRunner(Protocol)"),
            ("src/pyproject_hooks/__init__.py", 28, "if TYPE_CHECKING"),
            ("src/pyproject_hooks/__init__.py", 29, "import SubprocessRunner"),
            ("src/pyproject_hooks/__init__.py", 31, "__all__ +="),
        ),
        (
            ("src/pyproject_hooks/__init__.py", 28, 31),
            ("src/pyproject_hooks/_impl.py", 13, 25),
        ),
    ),
    (
        "PD02",
        "caller",
        "When the regular wheel metadata hook is absent and fallback is allowed, "
        "which code builds the wheel and passes it on for metadata extraction?",
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 170, "backend.prepare_metadata_for_build_wheel"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 178, "backend.build_wheel"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 179, "_get_wheel_metadata_from_wheel"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 180, "whl_basename"),
        ),
        (("src/pyproject_hooks/_in_process/_in_process.py", 160, 181),),
    ),
    (
        "PD03",
        "dependency",
        "How do multiple backend search directories travel through the environment "
        "from the hook caller to the subprocess, including the separator at both ends?",
        (
            ("src/pyproject_hooks/_impl.py", 382, "os.pathsep.join"),
            ("src/pyproject_hooks/_impl.py", 383, "_PYPROJECT_HOOKS_BACKEND_PATH"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 60, "_PYPROJECT_HOOKS_BACKEND_PATH"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 66, "split(os.pathsep)"),
        ),
        (
            ("src/pyproject_hooks/_impl.py", 381, 383),
            ("src/pyproject_hooks/_impl.py", 392, 396),
            ("src/pyproject_hooks/_in_process/_in_process.py", 58, 67),
        ),
    ),
    (
        "PD04",
        "bug",
        "A wheel contains a .dist-info directory under an extra parent folder. "
        "Why can metadata extraction still report that no such directory was found?",
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 218, "whl_zip.namelist"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 219, "re.match"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 224, "No .dist-info folder found"),
        ),
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 215, 224),
            ("src/pyproject_hooks/_in_process/_in_process.py", 238, 242),
        ),
    ),
    (
        "PD05",
        "impact",
        "If we rename default_subprocess_runner, which package import, public export "
        "and constructor default would need updating?",
        (
            ("src/pyproject_hooks/__init__.py", 11, "default_subprocess_runner"),
            ("src/pyproject_hooks/__init__.py", 21, "default_subprocess_runner"),
            ("src/pyproject_hooks/_impl.py", 145, "runner is None"),
            ("src/pyproject_hooks/_impl.py", 146, "runner = default_subprocess_runner"),
        ),
        (
            ("src/pyproject_hooks/__init__.py", 6, 13),
            ("src/pyproject_hooks/__init__.py", 16, 24),
            ("src/pyproject_hooks/_impl.py", 70, 74),
            ("src/pyproject_hooks/_impl.py", 129, 136),
            ("src/pyproject_hooks/_impl.py", 145, 146),
            ("src/pyproject_hooks/_impl.py", 153, 153),
        ),
    ),
    (
        "PD06",
        "test",
        "Which test builds a wheel into the current directory using a relative path, "
        "checks that the result has no directory separator and verifies the ZIP archive?",
        (
            ("tests/test_call_hooks.py", 115, 'build_wheel("."'),
            ("tests/test_call_hooks.py", 118, "os.sep not in whl_file"),
            ("tests/test_call_hooks.py", 122, "assert zipfile.is_zipfile"),
        ),
        (("tests/test_call_hooks.py", 111, 122),),
    ),
    (
        "PD07",
        "caller",
        "Where does the public sdist builder call the shared hook dispatcher with "
        "an absolute output directory and the caller's configuration settings?",
        (
            ("src/pyproject_hooks/_impl.py", 370, "self._call_hook"),
            ("src/pyproject_hooks/_impl.py", 371, '"build_sdist"'),
            ("src/pyproject_hooks/_impl.py", 373, "abspath(sdist_directory)"),
            ("src/pyproject_hooks/_impl.py", 374, '"config_settings": config_settings'),
        ),
        (("src/pyproject_hooks/_impl.py", 360, 376),),
    ),
    (
        "PD08",
        "dependency",
        "How does the minimal editable sample reuse another backend's wheel builder, "
        "and where does that implementation open the output archive?",
        (
            ("tests/samples/buildsys_pkgs/buildsys_minimal_editable.py", 1, "from buildsys_minimal import"),
            ("tests/samples/buildsys_pkgs/buildsys_minimal_editable.py", 3, "build_editable = build_wheel"),
            ("tests/samples/buildsys_pkgs/buildsys_minimal.py", 11, "def build_wheel"),
            ("tests/samples/buildsys_pkgs/buildsys_minimal.py", 13, "ZipFile(pjoin"),
        ),
        (
            ("tests/samples/buildsys_pkgs/buildsys_minimal.py", 8, 8),
            ("tests/samples/buildsys_pkgs/buildsys_minimal.py", 11, 18),
            ("tests/samples/buildsys_pkgs/buildsys_minimal_editable.py", 1, 1),
            ("tests/samples/buildsys_pkgs/buildsys_minimal_editable.py", 3, 3),
        ),
    ),
)

CHECK = (
    (
        "PC01",
        "definition",
        "How does the quiet subprocess runner apply environment overrides without "
        "changing the parent environment, and where does it send standard error?",
        (
            ("src/pyproject_hooks/_impl.py", 86, "def quiet_subprocess_runner"),
            ("src/pyproject_hooks/_impl.py", 95, "os.environ.copy()"),
            ("src/pyproject_hooks/_impl.py", 97, "env.update(extra_environ)"),
            ("src/pyproject_hooks/_impl.py", 99, "stderr=STDOUT"),
        ),
        (("src/pyproject_hooks/_impl.py", 86, 99),),
    ),
    (
        "PC02",
        "definition",
        "How does the in-tree backend finder determine the top-level package "
        "of a dotted backend name, and what does it return for submodule lookups?",
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 92, "backend_module.partition"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 94, "def find_spec"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 95, 'if "." in fullname'),
            ("src/pyproject_hooks/_in_process/_in_process.py", 97, "return None"),
        ),
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 81, 82),
            ("src/pyproject_hooks/_in_process/_in_process.py", 89, 101),
        ),
    ),
    (
        "PC03",
        "caller",
        "For a backend specified as mypkg:factory.builder, which code imports "
        "the module and walks the attributes to get the object used for hooks?",
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 62, "ep.partition"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 70, "import_module(mod_path)"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 76, "obj_path.split"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 77, "getattr(obj, path_part)"),
        ),
        (("src/pyproject_hooks/_in_process/_in_process.py", 58, 78),),
    ),
    (
        "PC04",
        "caller",
        "In the in-tree backend tests, which helper passes a path override to "
        "BuildBackendHookCaller and reads the project's backend-path when none is given?",
        (
            ("tests/test_inplace_hooks.py", 18, "def get_hooks"),
            ("tests/test_inplace_hooks.py", 24, "if path is None"),
            ("tests/test_inplace_hooks.py", 25, "backend-path"),
            ("tests/test_inplace_hooks.py", 26, "BuildBackendHookCaller(source_dir"),
        ),
        (("tests/test_inplace_hooks.py", 18, 26),),
    ),
    (
        "PC05",
        "dependency",
        "Trace how the caller packages hook keyword arguments in the control "
        "directory and how the subprocess loads and unpacks them for the hook.",
        (
            ("src/pyproject_hooks/_impl.py", 386, "hook_input ="),
            ("src/pyproject_hooks/_impl.py", 387, "write_json(hook_input"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 369, "hook_input = read_json"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 373, 'hook(**hook_input["kwargs"])'),
        ),
        (
            ("src/pyproject_hooks/_impl.py", 385, 387),
            ("src/pyproject_hooks/_impl.py", 390, 396),
            ("src/pyproject_hooks/_in_process/_in_process.py", 356, 357),
            ("src/pyproject_hooks/_in_process/_in_process.py", 367, 373),
        ),
    ),
    (
        "PC06",
        "dependency",
        "The pkg1 wheel builder finds Python sources with a relative glob. "
        "How does the source directory become the working directory of the default "
        "subprocess so that the glob works?",
        (
            ("tests/samples/buildsys_pkgs/buildsys.py", 40, 'glob("*.py")'),
            ("src/pyproject_hooks/_impl.py", 148, "self.source_dir = abspath"),
            ("src/pyproject_hooks/_impl.py", 394, "cwd=self.source_dir"),
            ("src/pyproject_hooks/_impl.py", 83, "check_call(cmd, cwd=cwd"),
        ),
        (
            ("src/pyproject_hooks/_impl.py", 70, 74),
            ("src/pyproject_hooks/_impl.py", 79, 83),
            ("src/pyproject_hooks/_impl.py", 145, 148),
            ("src/pyproject_hooks/_impl.py", 153, 153),
            ("src/pyproject_hooks/_impl.py", 392, 396),
            ("tests/samples/buildsys_pkgs/buildsys.py", 37, 44),
        ),
    ),
    (
        "PC07",
        "bug",
        "A new hook function exists in the subprocess module, but invoking it "
        "still exits with an unknown hook error. What blocks it before function lookup?",
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 340, "HOOK_NAMES ="),
            ("src/pyproject_hooks/_in_process/_in_process.py", 358, "hook_name not in HOOK_NAMES"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 359, "Unknown hook"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 367, "globals()[hook_name]"),
        ),
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 340, 350),
            ("src/pyproject_hooks/_in_process/_in_process.py", 353, 359),
            ("src/pyproject_hooks/_in_process/_in_process.py", 367, 367),
        ),
    ),
    (
        "PC08",
        "bug",
        "The subprocess docstring for querying sdist requirements mentions wheels. "
        "Which backend method does the implementation actually look up, and what "
        "does it return if the method is absent?",
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 307, "get_requires_for_build_wheel"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 313, "backend.get_requires_for_build_sdist"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 314, "except AttributeError"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 315, "return []"),
        ),
        (("src/pyproject_hooks/_in_process/_in_process.py", 306, 317),),
    ),
    (
        "PC09",
        "impact",
        "If we rename the feature string advertised for editable builds, where "
        "is it produced and which two sample expectations need changing?",
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 127, 'hasattr(backend, "build_editable")'),
            ("src/pyproject_hooks/_in_process/_in_process.py", 128, 'features.append("build_editable")'),
            ("tests/test_call_hooks.py", 218, '"pkg1", ["build_editable"]'),
            ("tests/test_call_hooks.py", 220, '"pkg3", ["build_editable"]'),
        ),
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 119, 129),
            ("tests/test_call_hooks.py", 215, 227),
        ),
    ),
    (
        "PC10",
        "impact",
        "If we change the response flag for an unsupported sdist operation, "
        "which subprocess error handler and caller exception branch must agree?",
        (
            ("src/pyproject_hooks/_in_process/_in_process.py", 378, "except GotUnsupportedOperation"),
            ("src/pyproject_hooks/_in_process/_in_process.py", 379, 'json_out["unsupported"]'),
            ("src/pyproject_hooks/_impl.py", 399, 'data.get("unsupported")'),
            ("src/pyproject_hooks/_impl.py", 400, "raise UnsupportedOperation"),
        ),
        (
            ("src/pyproject_hooks/_impl.py", 398, 400),
            ("src/pyproject_hooks/_in_process/_in_process.py", 331, 337),
            ("src/pyproject_hooks/_in_process/_in_process.py", 371, 373),
            ("src/pyproject_hooks/_in_process/_in_process.py", 378, 380),
            ("src/pyproject_hooks/_in_process/_in_process.py", 385, 385),
        ),
    ),
    (
        "PC11",
        "test",
        "Which regression test installs a competing import finder pointing to a "
        "backend that would fail, then confirms the in-tree backend still answers?",
        (
            ("tests/test_inplace_hooks.py", 85, "raise ImportError"),
            ("tests/test_inplace_hooks.py", 86, "install_finder_with_sitecustomize"),
            ("tests/test_inplace_hooks.py", 88, "get_requires_for_build_sdist"),
            ("tests/test_inplace_hooks.py", 89, "intree_backend_called"),
        ),
        (
            ("tests/test_inplace_hooks.py", 72, 89),
            ("tests/test_inplace_hooks.py", 103, 122),
        ),
    ),
    (
        "PC12",
        "test",
        "Which test disables fallback for regular wheel metadata preparation "
        "and checks the missing hook's name both as an attribute and in the error text?",
        (
            ("tests/test_hook_fallbacks.py", 79, "pytest.raises(HookMissing)"),
            ("tests/test_hook_fallbacks.py", 81, "_allow_fallback=False"),
            ("tests/test_hook_fallbacks.py", 85, "== e.hook_name"),
            ("tests/test_hook_fallbacks.py", 86, "in str(e)"),
        ),
        (("tests/test_hook_fallbacks.py", 74, 86),),
    ),
)
