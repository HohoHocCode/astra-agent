"""Public Y split and development inputs. Only project data crosses into a trial."""
from .protocol import require

ALL = tuple(f"Y{i:02}" for i in range(1, 33))
DEV = tuple(k for i, k in enumerate(ALL) if i % 4 < 2)
CHECK = tuple(k for k in ALL if k not in DEV)
_FAMILIES = ("misleading", "detour", "useful", "both_direct", "both_indirect",
             "duplicate_targets", "wider_or_changed", "controls")


def family(key):
    require(key in ALL, "unknown_generalization_fixture")
    return _FAMILIES[ALL.index(key) // 4]


def _project(name, query, modules, route=None, *, previous=None):
    def files(sources):
        return {f"src/{name}/{path}.py": body for path, body in sources.items()}

    return dict(project=name, query=query, files=files(modules), route=route,
                seed=files({**modules, **previous}) if previous else None)


# Independent source snippets. A module may contain calls from unrelated definitions.
_DEVELOPMENT = {
    "Y01": _project("horizon", "Trace calls from `render` to `tint`.", {
        "render": "from .theme import tint as color\n\ndef render(p):\n    return color(p + 2)\n",
        "spool": "from .queue import enqueue\n\ndef render(p):\n    return enqueue(p)\n",
        "queue": "def enqueue(p):\n    return limit(p)\n\ndef limit(p):\n    return min(p, 255)\n",
        "theme": "def tint(p):\n    return p % 256\n",
    }, "horizon.spool:render"),
    "Y02": _project("sundial", "Trace calls from `calibrate` to `offset`.", {
        "tables": "def offset(t):\n    return t - 60\n",
        "clock/calibrate": "from .. import tables\n\ndef calibrate(t):\n    return tables.offset(t)\n",
        "clock/manual": "from sundial.tables import offset\n\n"
                        "def display(t):\n    return offset(t)\n\n"
                        "def calibrate(t):\n    return normalize(t)\n\n"
                        "def normalize(t):\n    return t % 1440\n",
    }, "sundial.clock.manual:calibrate"),
    "Y05": _project("luthier", "Trace calls from `tune` to `pitch`.", {
        "manual": "from .scale import pitch\n\ndef tune(n):\n    return transpose(n)\n\n"
                  "def transpose(n):\n    return pitch(n + 12)\n",
        "scale": "def pitch(n):\n    return 440 * 2 ** ((n - 69) / 12)\n",
        "tune": "import luthier.scale as tones\n\ndef tune(n):\n    return tones.pitch(n)\n",
    }, "luthier.manual:tune"),
    "Y06": _project("hinterland", "Trace calls from `route` to `reserve`.", {
        "route": "from .capacity import reserve\n\ndef route(n):\n    return reserve(n)\n",
        "remote": "from .booking import request\n\ndef route(n):\n    return request(n)\n",
        "booking": "from .capacity import reserve as hold\n\n"
                   "def request(n):\n    return bundle(n)\n\n"
                   "def bundle(n):\n    return hold(n + 1)\n",
        "capacity": "def reserve(n):\n    return n <= 20\n",
    }, "hinterland.remote:route"),
    "Y09": _project("grain", "Trace calls from `pack` to `seal`.", {
        "pack": "from .tray import seal\n\ndef pack(n):\n    return max(1, n)\n\n"
                "def close_box(n):\n    return seal(n)\n",
        "line": "from . import tray\n\ndef pack(n):\n    return tray.seal(n)\n",
        "tray": "def seal(n):\n    return n * 3\n",
    }, "grain.line:pack"),
    "Y10": _project("windlass", "Trace calls from `unwind` to `unroll`.", {
        "api/unwind": "from ..archive import unroll\n\ndef unwind(n):\n    return n // 2\n\n"
                      "def restore(n):\n    return unroll(n)\n",
        "api/stream": "from ..archive import unroll as expand\n\n"
                      "def unwind(n):\n    return expand(n * 2)\n",
        "archive": "def unroll(n):\n    return n + 1\n",
    }, "windlass.api.stream:unwind"),
    "Y13": _project("fable", "Trace calls from `review` to `grade`.", {
        "batch": "from .rubric import grade\n\ndef review(n):\n    return grade(n)\n",
        "panel": "import fable.rubric as rubric\n\n"
                 "def review(n):\n    return rubric.grade(round_up(n))\n\n"
                 "def round_up(n):\n    return n + 1\n",
        "rubric": "def grade(n):\n    return n >= 5\n",
    }, "fable.panel:review"),
    "Y14": _project("townhall", "Trace calls from `announce` to `format_line`.", {
        "local/announce": "from ..copy import format_line\n\n"
                          "def announce(msg):\n    return format_line(msg)\n",
        "national/feed": "from townhall.copy import format_line as show\n\n"
                         "def announce(msg):\n    return show('News ' + msg)\n",
        "copy": "def format_line(msg):\n    return msg + '.'\n",
    }, "townhall.national.feed:announce"),
    "Y17": _project("orchard", "Trace calls from `germinate` to `water`.", {
        "germinate": "from .care import soak\n\ndef germinate(n):\n    return soak(n)\n",
        "nursery": "from .care import soak\n\ndef germinate(n):\n    return prepare(n)\n\n"
                   "def prepare(n):\n    return soak(n * 2)\n",
        "care": "def soak(n):\n    return water(n + 2)\n\ndef water(n):\n    return n / 10\n",
    }, "orchard.nursery:germinate"),
    "Y18": _project("postbag", "Trace calls from `sort` to `deliver`.", {
        "sort": "from .express import rush\n\ndef sort(n):\n    return rush(n)\n",
        "surface": "from .depot import deliver\n\ndef sort(n):\n    return stack(n)\n\n"
                   "def stack(n):\n    return deliver(n * 4)\n",
        "express": "import postbag.depot\n\ndef rush(n):\n    return postbag.depot.deliver(n)\n",
        "depot": "def deliver(n):\n    return max(1, n)\n",
    }, "postbag.surface:sort"),
    "Y21": _project("berth", "Trace calls from `schedule` to `book`.", {
        "schedule": "from .east import book\n\ndef schedule(n):\n    return book(n)\n",
        "east": "def book(n):\n    return n < 8\n",
        "west": "def book(n):\n    return n < 12\n",
        "dock": "from . import west\n\ndef schedule(n):\n    return west.book(n)\n",
    }, "berth.dock:schedule"),
    "Y22": _project("ward", "Trace calls from `checkin` to `admit`.", {
        "checkin": "from .day import admit as allow\n\ndef checkin(n):\n    return allow(n)\n",
        "walkup": "from .night import admit\n\ndef checkin(n):\n    return n + 1\n\n"
                  "def transfer(n):\n    return admit(n)\n",
        "day": "def admit(n):\n    return n <= 30\n",
        "night": "def admit(n):\n    return n <= 5\n",
    }, "ward.walkup:checkin"),
    "Y25": _project("guild", "Trace calls from `enroll` to `issue`.", {
        "enroll": "def enroll(n):\n    return n\n",
        "counter": "from .badge import issue\n\ndef enroll(n):\n    return issue(n)\n",
        "kiosk": "from .badge import issue\n\ndef enroll(n):\n    return issue(n + 100)\n",
        "badge": "def issue(n):\n    return n * 10\n",
    }, "guild.kiosk:enroll"),
    "Y26": _project("aperture", "Trace calls from `focus` to `snap`.", {
        "focus": "from .lens import snap\n\ndef focus(n):\n    return snap(n + 1)\n",
        "auto": "def focus(n):\n    return n\n",
        "lens": "def snap(n):\n    return n % 16\n",
    }, "aperture.auto:focus", previous={
        "focus": "def focus(n):\n    return n + 1\n",
        "auto": "from .lens import snap\n\ndef focus(n):\n    return snap(n)\n",
    }),
    "Y29": _project("salvage", "Trace calls from `restore` to `recover`.", {
        "archive": "def recover(n):\n    return n - 1\n",
        "browse": "from .archive import recover\n\ndef preview(n):\n    return recover(n)\n",
    }),
    "Y30": _project("vellum", "Delete the draft.", {
        "draft": "def preview(page):\n    return page[:40]\n",
    }),
}


def sample(key):
    require(key in ALL, "unknown_generalization_fixture")
    if key in CHECK:
        from .generalization_check import sample as check_sample
        return check_sample(key)
    case = _DEVELOPMENT[key]
    return {**case, "files": dict(case["files"]), "seed": case["seed"] and dict(case["seed"])}
