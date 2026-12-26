"""Fresh CPU-only projects for the X series. Keys never reach the driver."""
from .analysis_fixture import inputs
from .protocol import require

ALL = tuple(f"X{i:02}" for i in range(1, 33))
DEV = tuple(k for i, k in enumerate(ALL) if i % 4 < 2)
CHECK = tuple(k for k in ALL if k not in DEV)
ORIGINS = ("origin1", "origin2", "origin3")
_NAMES = """tulip atlas oak plum amber kiln grove birch delta frostline falcon fir
lakefront moor inlet garnet brook glade hemp indigo opal copper jet pine loom
palm harborview pinecone apricot kite pond shell""".split()
_OPS = (("process", "settle"), ("dispatch", "charge"), ("publish", "notify"),
        ("confirm", "credit"))


def sample(key):
    if key in ORIGINS:
        snapshots, route = inputs("A09", ORIGINS.index(key))
        project, files, query = snapshots[0]
        return dict(project=project, files=files, query=query, route=route, seed=None)
    require(key in ALL, "unknown_sandbox_fixture")
    i = ALL.index(key)
    group, variant = divmod(i, 4)
    name = _NAMES[i]
    package = name + (".core" if variant in (1, 2) else "")
    prefix = "src/" + package.replace(".", "/") + "/"
    start, end = _OPS[variant]
    query = f"Trace calls from `{start}` to `{end}`."
    files = {prefix + "ledger.py": f"def {end}(x):\n    return x + {i+1}\n\n"
             "def quote(x):\n    return x\n"}

    def wrapper(module, function, source, target):
        base = package + "." if variant >= 2 else "."
        alias = " as invoke" if variant % 2 else ""
        call = "invoke" if alias else target
        files[prefix + module + ".py"] = (
            f"from {base}{source} import {target}{alias}\n\ndef {function}(x):\n"
            f"    return {call}(x)\n")

    left, right = (("alpha", "omega") if variant % 2 == 0 else ("front", "side"))
    route = f"{package}.{right}:{start}"
    source, target = "ledger", end
    if group in (3, 4):
        wrapper("bridge", "relay", source, target)
        source, target = "bridge", "relay"
        if group == 4:
            wrapper("gateway", "send", source, target)
            source, target = "gateway", "send"
    if group == 1:
        # Deliberately bias file ranking toward the distractor.
        left = "a_" + start
    second = group in (1, 4) or (group in (3, 5) and variant % 2 == 1)
    live, decoy = (right, left) if second else (left, right)
    wrapper(live, start, source, target)
    if group < 6 or (group == 6 and variant % 2):
        wrapper(decoy, start, "ledger", end if group == 2 else "quote")
    seed = None
    if group == 5:
        seed = dict(files)
        files[prefix + "ledger.py"] += "\n# revised schedule\n"
    if group >= 6:
        route = None
    if group == 7:
        query = "Delete the sample file." if variant % 2 else "Locate function `missing`."
    if variant in (1, 3):
        files = dict(reversed(tuple(files.items())))
    return dict(project=name, query=query, files=files, route=route, seed=seed)
