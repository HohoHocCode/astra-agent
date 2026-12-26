"""Fixed synthetic histories. A planner sees only files, query and the normal advice API."""
from .protocol import require

DAYS = (1, 7, 30, 90)
CAPS = (4, 12)
ARMS = ("off", "stateless", "hybrid", "selective", "quality")
EPOCH = 1_700_000_000
FAMILIES = ("stable", "waste", "recovery", "drift", "old", "invalid", "repeat", "sparse")
PROJECTS = (
    "cobalt", "nickel", "zinc", "silver", "kite", "swift", "finch", "stork",
    "maple", "cedar", "birch", "olive", "rail", "ferry", "metro", "shuttle",
    "mint", "sage", "clove", "thyme", "luna", "nova", "comet", "orbit",
    "piano", "cello", "flute", "harp", "coral", "reef", "tide", "wave",
)
ALL = tuple(f"Q{i:02}" for i in range(1, 33))
DEV = tuple(q for i, q in enumerate(ALL) if i % 4 < 2)
CHECK = tuple(q for q in ALL if q not in DEV)
SPLITS = {"dev": DEV, "check": CHECK, "all": ALL}


def scenario(key):
    require(key in ALL, "unknown_task")
    number = ALL.index(key)
    return FAMILIES[number // 4], PROJECTS[number], number % 4


def sample(key, day):
    family, project, variant = scenario(key)
    require(day in (0, *DAYS), "invalid_day")
    prefix = "src/" + project + "/"
    # Identically connected modules give the planner a real ordering choice.
    # In two fault groups the natural first choice already solves the task.
    first = family in ("waste", "recovery")
    real, other = ("alpha", "omega") if first else ("omega", "alpha")
    changed = family == "drift" and day >= 30
    if changed:
        real = "replacement"
    leaf = "reprice" if changed and variant % 2 else "settle"
    entry = "submit" if variant < 2 else "dispatch"
    middle = family == "recovery" and variant % 2
    files = {
        prefix + "rates.py": (f"def {leaf}(x):\n    return x + {variant+1}\n\n"
                              "def preview(x):\n    return str(x)\n"),
    }
    for name, fn in ((real, leaf), (other, "preview")):
        branch = "live" if fn == leaf else "archive"
        source = f"from .rates import {fn}\n\ndef {entry}(x):\n    return {fn}(x)\n"
        if middle:
            source = (f"from .{branch} import transfer\n\ndef {entry}(x):\n"
                      "    return transfer(x)\n")
            files[prefix + branch + ".py"] = (
                f"from .rates import {fn}\n\ndef transfer(x):\n    return {fn}(x)\n")
        files[prefix + name + ".py"] = source
    if family == "old" and variant % 2:
        files[prefix + "rates.py"] += "#" * 18500
    query = f"Trace calls from `{entry}` to `{leaf}`."
    if family == "sparse" and day >= 30:
        query = "Delete a file." if variant % 2 else "Locate function `missing`."
    return project, files, query
