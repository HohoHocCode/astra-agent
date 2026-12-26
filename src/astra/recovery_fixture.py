"""Read-only synthetic Python projects for the recovery study. No grading data."""
from .protocol import require

ALL = tuple(f"Z{i:02}" for i in range(1, 33))
DEV = tuple(key for i, key in enumerate(ALL) if i % 4 < 2)
CHECK = tuple(key for key in ALL if key not in DEV)
_FAMILIES = (
    "root_recovery", "deep_recovery", "competing_dead_ends", "attempt_ceiling",
    "multiple_routes", "cycles_and_names", "retained_prefix", "abstention",
)


def family(key):
    require(key in ALL, "unknown_recovery_project")
    return _FAMILIES[ALL.index(key) // 4]


# Each entry supplies a package, a request and the literal bodies of its modules.
# The files are indexed as text. Their functions are never imported or executed.
_DEV = {
    "Z01": ("marina", "Trace calls from `berth` to `moor`.", {
        "berth": (
            "def berth():\n    return depth(), tide()\n"
            "def depth():\n    return 12\n"
            "def tide():\n    return 'low'\n"
        ),
        "pier": (
            "def berth():\n    return moor()\n"
            "def moor():\n    return 'tied'\n"
        ),
    }),
    "Z02": ("press", "Trace calls from `release` to `archive`.", {
        "release": (
            "from .plate import clean\nfrom .proof import check_ink\n"
            "def release():\n    return check_ink() and clean()\n"
        ),
        "plate": "def clean():\n    return True\n",
        "proof": "def check_ink():\n    return True\n",
        "online": (
            "def release():\n    return archive(1)\n"
            "def archive(page):\n    return ('stored', page)\n"
        ),
    }),
    "Z05": ("kiln", "Trace calls from `temper` to `coat`.", {
        "temper": (
            "from .finish import coat\n"
            "def temper():\n    return glaze(), fan()\n"
            "def fan():\n    return 3\n"
            "def glaze():\n    return coat('clay')\n"
        ),
        "finish": "def coat(base):\n    return 'glazed ' + base\n",
        "gauge": "def temper():\n    return 800\n",
    }),
    "Z06": ("garden", "Trace calls from `sow` to `sprout`.", {
        "sow": (
            "from .beds import drip\n"
            "def sow():\n    return inspect(), water()\n"
            "def inspect():\n    return 'damp'\n"
            "def water():\n    return drip(2)\n"
        ),
        "beds": (
            "def drip(amount):\n    return sprout(amount > 0)\n"
            "def sprout(ready):\n    return ready\n"
        ),
        "inventory": (
            "def sow():\n    return count()\n"
            "def count():\n    return 5\n"
        ),
    }),
    "Z09": ("tickets", "Trace calls from `issue_ticket` to `stamp`.", {
        "issue": (
            "def issue_ticket():\n    return price(), audit(), cache()\n"
            "def price():\n    return 10\n"
            "def audit():\n    return 'ok'\n"
            "def cache():\n    return ()\n"
        ),
        "window": (
            "def issue_ticket():\n    return stamp(7)\n"
            "def stamp(number):\n    return ('valid', number)\n"
        ),
    }),
    "Z10": ("studio", "Trace calls from `mix` to `render`.", {
        "console": (
            "from .tracks import bass, treble\n"
            "def mix():\n    return channels(), master()\n"
            "def channels():\n    return treble() + bass()\n"
            "def master():\n    return render(2)\n"
            "def render(count):\n    return ('stereo', count)\n"
        ),
        "tracks": (
            "def treble():\n    return 1\n"
            "def bass():\n    return 4\n"
        ),
    }),
    "Z13": ("parcel", "Trace calls from `pack` to `label`.", {
        "pack": (
            "from .scales import weigh\n"
            "def pack():\n    return weigh()\n"
        ),
        "scales": (
            "def weigh():\n    return gross() - tare()\n"
            "def gross():\n    return 8\n"
            "def tare():\n    return 1\n"
        ),
        "dispatch": (
            "def pack():\n    return label('box')\n"
            "def label(item):\n    return (item, 'posted')\n"
        ),
    }),
    "Z14": ("plotter", "Trace calls from `draw` to `display`.", {
        "draw": (
            "def draw():\n    return layout(), paint()\n"
            "def layout():\n    return header() + margin()\n"
            "def header():\n    return 16\n"
            "def margin():\n    return 8\n"
            "def paint():\n    return 'blue'\n"
        ),
        "preview": (
            "def draw():\n    return canvas()\n"
            "def canvas():\n    return display(64)\n"
            "def display(size):\n    return (size, size)\n"
        ),
    }),
    "Z17": ("freight", "Trace calls from `ship` to `arrive`.", {
        "ship": (
            "from .yard import arrive\n"
            "def ship():\n    return dispatch()\n"
            "def dispatch():\n    return truck()\n"
            "def truck():\n    return arrive('road')\n"
        ),
        "rail": (
            "from .yard import arrive\n"
            "def ship():\n    return arrive('rail')\n"
        ),
        "yard": "def arrive(mode):\n    return mode\n",
    }),
    "Z18": ("album", "Trace calls from `publish` to `store`.", {
        "batch": (
            "from .vault import store\n"
            "def publish():\n    return expand(), save()\n"
            "def expand():\n    return annotate()\n"
            "def annotate():\n    return store('captioned')\n"
            "def save():\n    return store('raw')\n"
        ),
        "vault": "def store(version):\n    return version\n",
    }),
    "Z21": ("lathe", "Trace calls from `rotate` to `settle`.", {
        "rotate": (
            "from .motor import settle\n"
            "def rotate(n=1):\n    return (balance(n), drive()) if n else ()\n"
            "def balance(n):\n    return rotate(n - 1)\n"
            "def drive():\n    return settle(10)\n"
        ),
        "motor": "def settle(speed):\n    return speed\n",
        "dial": "def rotate():\n    return 'clockwise'\n",
    }),
    "Z22": ("foundry", "Trace calls from `refine` to `cast`.", {
        "refine": (
            "def refine(n=2):\n    return heat(n) if n else 0\n"
            "def heat(n):\n    return refine(n - 1)\n"
        ),
        "mould": (
            "def refine():\n    return heat()\n"
            "def heat():\n    return cast('iron')\n"
            "def cast(metal):\n    return (metal, 'solid')\n"
        ),
    }),
    "Z25": ("cafe", "Trace calls from `blend` to `serve`.", {
        "bar": (
            "from .counter import prepare\n"
            "def blend():\n    return prepare()\n"
        ),
        "counter": (
            "from .tray import serve\n"
            "def prepare():\n    return audit(), combine()\n"
            "def audit():\n    return 2\n"
            "def combine():\n    return serve('tea')\n"
        ),
        "tray": "def serve(drink):\n    return drink\n",
    }),
    "Z26": ("atlas", "Trace calls from `map_route` to `emit`.", {
        "route": (
            "from .tiles import project\n"
            "def map_route():\n    return project()\n"
        ),
        "tiles": (
            "from .vector import emit\n"
            "def project():\n    return trace_line(), bounds()\n"
            "def bounds():\n    return (0, 8)\n"
            "def trace_line():\n    return emit((1, 2))\n"
        ),
        "vector": "def emit(point):\n    return point\n",
        "index": "def map_route():\n    return ('north', 'west')\n",
    }),
    "Z29": ("weaver", "Trace calls from `weave` to `fold`.", {
        "loom": (
            "from .yarn import warp, weft\n"
            "def weave():\n    return warp() + weft()\n"
        ),
        "yarn": (
            "def warp():\n    return 8\n"
            "def weft():\n    return 5\n"
        ),
        "linen": "def fold():\n    return 'folded'\n",
    }),
    "Z30": ("lantern", "Trace calls from `light` to `glow`. Then run `light`.", {
        "lamp": (
            "from .wick import glow\n"
            "def light():\n    return glow()\n"
        ),
        "wick": "def glow():\n    return 'warm'\n",
    }),
}


def sample(key):
    require(key in ALL, "unknown_recovery_project")
    if key in CHECK:
        from .recovery_check import sample as check_sample
        return check_sample(key)
    package, query, modules = _DEV[key]
    files = {f"src/{package}/{name}.py": body for name, body in modules.items()}
    return {"project": package, "files": files, "query": query}
