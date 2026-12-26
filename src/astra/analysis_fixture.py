"""Synthetic input generator. Task identifiers never reach a policy or diagnosis."""
from .protocol import require

ALL = tuple(f"A{n:02}" for n in range(1, 33))
DEV = tuple(k for i, k in enumerate(ALL) if i % 4 < 2)
CHECK = tuple(k for k in ALL if k not in DEV)
SPLITS = {"all": ALL, "dev": DEV, "check": CHECK}
CAPS = (4, 12)
DAYS = (1, 7)
ARMS = ("stateless", "hybrid", "quality")
NAMES = ("orchard harbor meadow snow cloud otter elm stone breeze valley compass pool quartz dawn coral station ferris canal reed stream crystal gem ash river frost peak lake cedar violet dune marsh island").split()
OPERATIONS = (("ship", "rate"), ("book", "price"), ("accept", "tax"), ("reserve", "cost"),
              ("approve", "score"), ("send", "fee"), ("record", "scale"), ("assign", "total"))


def inputs(key, variant):
    """Three historical projects followed by an unseen transfer project."""
    require(key in ALL and type(variant) is int and 0 <= variant < 4, "unknown_analysis_input")
    i = ALL.index(key)
    family, flavor = divmod(i, 4)
    index = (flavor * 2 + variant) % len(OPERATIONS)
    start, end = OPERATIONS[index]
    name = NAMES[(i * 5 + variant) % len(NAMES)] + "_" + str(i * 4 + variant)
    nested = (variant + flavor) % 2
    package = name + (".actions" if nested else "")
    prefix = "src/" + package.replace(".", "/") + "/"
    leaf = "pricing" if flavor < 2 else "rules"
    left, right = (("origin", "peer") if flavor % 2 == 0 else ("current", "previous"))
    query = f"Trace calls from `{start}` to `{end}`."
    double = family in (0, 1, 2, 5) or (family == 6 and flavor % 2 and variant in (0, 1))
    real, other = right, left
    if family == 0:
        # A lexically attractive path can point to the wrong implementation.
        real, other = ("base", "zz_"+start) if not nested else ("zzcore", "aa_"+start)
    if family == 2:
        real, other = left, right
    if not double:
        real = left
    paths = {}
    suffix = flavor + 3*variant + 1
    paths[prefix+leaf+".py"] = (f"def {end}(value):\n    return value + {suffix}\n\n"
                                "def preview(value):\n    return str(value)\n")

    def wrapper(module, function, source, target):
        # Alternate absolute imports and relative imports. Reverse insertion
        # order independently of the real branch, including in check projects.
        imported = ("." if not nested else package+".") + source
        alias = f" as step_{variant}" if variant % 2 else ""
        call = f"step_{variant}" if alias else target
        paths[prefix + module + ".py"] = (
            f"from {imported} import {target}{alias}\n\ndef {function}(value):\n"
            f"    return {call}(value)\n")

    source, target = leaf, end
    if family == 3:
        for step in range(1 + (flavor+variant) % 2):
            bridge = "bridge" + str(step)
            symbol = f"forward_{step}"
            wrapper(bridge, symbol, source, target)
            source, target = bridge, symbol
    if family == 6 and flavor % 2 == 0:
        target = "preview"  # Requested destination exists but is unreachable.
    wrapper(real, start, source, target)
    if double:
        wrapper(other, start, leaf, "preview")
    if family == 4:
        # Below the raw scope threshold. The reply also carries metadata.
        path = prefix + (real if variant % 2 else leaf) + ".py"
        paths[path] += "#" * (16330 - len(paths[path].encode()))
    if family == 7 and flavor % 2 == 0:
        query = "Delete the sample file."
    if (variant + i) % 2:
        paths = dict(reversed(tuple(paths.items())))
    if variant == 3 or flavor >= 2:
        paths[prefix+"notes.py"] = "def documentation():\n    return 1\n"
    route = None
    later = dict(paths)
    if family == 2:
        route = f"{package}.{other}:{start}"
    if family == 5:
        route = f"{package}.{real}:{start}"
        later[prefix+leaf+".py"] += "\n# revised price schedule\n"
    return [(name, paths, query), (name, later, query)], route
