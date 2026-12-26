"""Read-only Python snapshots for the recovery transfer study. No grading data."""
from .protocol import require

ALL = tuple(f"G{i:02}" for i in range(1, 49))
MIXED, STRESS = ALL[:32], ALL[32:]
DEV = ("G01", "G02", "G09", "G10", "G17", "G18", "G25", "G26",
       "G33", "G34", "G37", "G38", "G41", "G42", "G45", "G46")
CHECK = tuple(key for key in ALL if key not in DEV)
_MIXED_FAMILIES = ("direct", "indirect", "competing_branches", "ambiguity_abstention")
_STRESS_FAMILIES = ("indirect_escape", "duplicate_endpoints", "deep_branch", "middle_retry")


def group(key):
    require(key in ALL, "unknown_recovery_transfer_project")
    return "mixed" if key in MIXED else "stress"


def family(key):
    if group(key) == "mixed":
        return _MIXED_FAMILIES[MIXED.index(key) // 8]
    return _STRESS_FAMILIES[STRESS.index(key) // 4]


# These are literal module bodies for static analysis. Never import the projects.
_DEV = {
    "G01": ("orchard", "Trace calls from `harvest` to `weigh`.", {
        "basket": (
            "def weigh(fruit, tare):\n    return fruit - tare\n"
            "def harvest():\n    return {'pears': weigh(24, tare=3)}\n"
        ),
    }),
    "G02": ("prism", "Trace calls from `refract` to `project`.", {
        "lens": (
            "from . import screen\n"
            "def refract():\n    ray = bend(45)\n    return screen.project(ray)\n"
            "def bend(angle):\n    return angle / 2\n"
        ),
        "screen": "def project(angle):\n    return (angle, 'blue')\n",
    }),
    "G09": ("beacon", "Trace calls from `signal` to `flash`.", {
        "tower": (
            "from .lamp import flash\n"
            "def signal(code):\n    return [pulse(unit) for unit in code]\n"
            "def pulse(unit):\n    return flash(3 if unit == '-' else 1)\n"
        ),
        "lamp": "def flash(duration):\n    return '*' * duration\n",
    }),
    "G10": ("pottery", "Trace calls from `shape` to `dry`.", {
        "wheel": "from .clay import turn\ndef shape():\n    return turn(6)\n",
        "clay": (
            "from .rack import rest\n"
            "def turn(radius):\n    if radius > 0:\n        return rest(radius * 2)\n"
        ),
        "rack": (
            "from .air import dry\n"
            "def rest(width):\n    return dry(width, hours=8)\n"
        ),
        "air": "def dry(width, hours):\n    return width - hours / 10\n",
    }),
    "G17": ("trolley", "Trace calls from `depart` to `arrive`.", {
        "depot": (
            "from .line import local, express\n"
            "def depart(fast):\n    return express() if fast else local()\n"
        ),
        "line": (
            "from .platform import arrive\n"
            "def express():\n    return arrive(2)\n"
            "def local():\n    return transfer('west')\n"
            "def transfer(side):\n    return arrive(1, side)\n"
        ),
        "platform": "def arrive(track, side='east'):\n    return track, side\n",
    }),
    "G18": ("glacier", "Trace calls from `survey` to `record`.", {
        "ridge": (
            "from .station import record\n"
            "def survey(depth=2):\n    return core(depth), pack(), profile()\n"
            "def core(depth):\n    return survey(depth - 1) if depth else None\n"
            "def pack():\n    return 'ice'\n"
            "def profile():\n    return record(31)\n"
        ),
        "station": "def record(thickness):\n    return {'cm': thickness}\n",
    }),
    "G25": ("library", "Trace calls from `reserve` to `lend`.", {
        "shelf": (
            "def reserve():\n    return find('atlas')\n"
            "def find(title):\n    return title in ('atlas', 'poems')\n"
        ),
        "desk": (
            "def find(title):\n    return lend(title)\n"
            "def lend(title):\n    return title, 14\n"
        ),
        "queue": "def reserve():\n    return 'waiting'\n",
    }),
    "G26": ("pastry", "Trace calls from `bake` to `cool`. Then execute `bake`.", {
        "oven": (
            "from .tray import cool\n"
            "def bake():\n    crust = crisp()\n    return cool(crust)\n"
            "def crisp():\n    return 'golden'\n"
        ),
        "tray": "def cool(crust):\n    return ('room temperature', crust)\n",
    }),
    "G33": ("planetarium", "Trace calls from `observe` to `focus`.", {
        "observe": (
            "def observe():\n    return altitude() - horizon()\n"
            "def altitude():\n    return 72\n"
            "def horizon():\n    return 12\n"
        ),
        "scope": (
            "def observe():\n    return align(4)\n"
            "def align(step):\n    return focus(step * 3)\n"
            "def focus(distance):\n    return distance, 'sharp'\n"
        ),
    }),
    "G34": ("textile", "Trace calls from `stitch` to `fasten`.", {
        "frame": (
            "from .needle import thread\n"
            "def stitch():\n    return {'edge': border(), 'seam': seam()}\n"
            "def border():\n    return fringe(), hem(), piping()\n"
            "def fringe():\n    return 3\n"
            "def hem():\n    return 1\n"
            "def piping():\n    return 2\n"
            "def seam():\n    return thread('linen')\n"
        ),
        "needle": (
            "def thread(fibre):\n    return fasten(fibre, 2)\n"
            "def fasten(fibre, knots):\n    return fibre * knots\n"
        ),
    }),
    "G37": ("observatory", "Trace calls from `expose` to `develop`.", {
        "expose": (
            "def expose():\n    return aperture() and shutter()\n"
            "def aperture():\n    return 8\n"
            "def shutter():\n    return True\n"
            "def develop():\n    return 'test strip'\n"
        ),
        "plate": (
            "def expose():\n    return develop('nebula')\n"
            "def develop(field):\n    return {'image': field}\n"
        ),
    }),
    "G38": ("drum", "Trace calls from `strike` to `resonate`.", {
        "kit": (
            "from . import bass, snare\n"
            "def strike():\n    return beat(), roll()\n"
            "def beat():\n    return count(), kick()\n"
            "def count():\n    return 4\n"
            "def kick():\n    return bass.resonate(80)\n"
            "def roll():\n    return snare.resonate(240)\n"
        ),
        "bass": "def resonate(hz):\n    return hz * 2\n",
        "snare": "def resonate(hz):\n    return hz + 5\n",
    }),
    "G41": ("windmill", "Trace calls from `spin` to `grind`.", {
        "spin": (
            "def spin():\n    return breeze(), shaft()\n"
            "def breeze():\n    return 'north'\n"
            "def shaft():\n    return grind(9)\n"
            "def grind(turns):\n    return turns // 3\n"
        ),
        "weather": "def spin():\n    return 'calm'\n",
    }),
    "G42": ("honey", "Trace calls from `extract` to `seal`.", {
        "comb": (
            "from .jars import seal\n"
            "def extract():\n    wax = scrape()\n    return filter_batch(), wax\n"
            "def scrape():\n    return 12\n"
            "def filter_batch():\n    return clarity(), pour(5)\n"
            "def clarity():\n    return 'clear'\n"
            "def pour(count):\n    return [seal(i) for i in range_ids(count)]\n"
            "def range_ids(count):\n    return (1, count)\n"
        ),
        "jars": "def seal(number):\n    return number, 'closed'\n",
    }),
    "G45": ("tunnel", "Trace calls from `cross` to `exit_gate`.", {
        "cross": (
            "def cross():\n    return check(), passage()\n"
            "def check():\n    return badge() or token()\n"
            "def badge():\n    return False\n"
            "def token():\n    return True\n"
            "def passage():\n    return exit_gate(3)\n"
            "def exit_gate(lane):\n    return lane\n"
        ),
        "bridge": "def cross():\n    return 'detour'\n",
    }),
    "G46": ("fountain", "Trace calls from `spray` to `collect`.", {
        "spray": (
            "from .basin import collect\n"
            "def spray(flow=2):\n    return mist(flow), stream(flow)\n"
            "def mist(flow):\n    return drift(flow) + settle(flow)\n"
            "def drift(flow):\n    return flow / 3\n"
            "def settle(flow):\n    return flow / 4\n"
            "def stream(flow):\n    return cascade(flow * 2)\n"
            "def cascade(volume):\n    return collect(volume)\n"
        ),
        "basin": "def collect(volume):\n    return {'litres': volume}\n",
        "nozzle": (
            "def spray():\n    return pressure()\n"
            "def pressure():\n    return 15\n"
        ),
    }),
}


def sample(key):
    require(key in ALL, "unknown_recovery_transfer_project")
    if key in CHECK:
        from .recovery_transfer_check import sample as check_sample
        return check_sample(key)
    package, query, modules = _DEV[key]
    files = {f"src/{package}/{name}.py": body for name, body in modules.items()}
    return {"project": package, "files": files, "query": query}
