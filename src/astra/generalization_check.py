"""Independent Check inputs. Each package is source text for static inspection."""
from .protocol import require


# Project, request, historical preference and current snapshot.
_PROJECTS = {
    "Y03": (
        "shoal", "Trace calls from `plot_soundings` to `correct_tide`.",
        "shoal.preview:plot_soundings",
        {
            "src/shoal/soundings.py": (
                "from .datum import correct_tide\n\n"
                "def plot_soundings(depths, level):\n"
                "    return [correct_tide(d, level) for d in depths]\n"
            ),
            "src/shoal/datum.py": (
                "def correct_tide(depth, level):\n"
                "    return depth - level\n"
            ),
            "src/shoal/preview.py": (
                "from . import bounds\n\n"
                "def plot_soundings(depths, level):\n"
                "    return bounds.span(depths), bounds.mark(level)\n"
            ),
            "src/shoal/bounds.py": (
                "def span(readings):\n"
                "    return mark(min(readings)), mark(max(readings))\n\n"
                "def mark(value):\n"
                "    return value // 5 * 5\n"
            ),
        },
    ),
    "Y04": (
        "kiln", "Trace calls from `firing_cycle` to `limit_heat`.",
        "kiln.archive:firing_cycle",
        {
            "src/kiln/archive.py": (
                "import kiln.schedule as plan\n\n"
                "def firing_cycle(cone, batches):\n"
                "    return plan.slot(cone, batches)\n"
            ),
            "src/kiln/schedule.py": (
                "from .timing import duration\n\n"
                "def slot(cone, groups):\n"
                "    hours = duration(cone) * groups\n"
                "    return hours // 24, hours % 24\n"
            ),
            "src/kiln/timing.py": (
                "def duration(cone):\n"
                "    if cone < 5:\n"
                "        return 6\n"
                "    return 9 + soak(cone)\n\n"
                "def soak(cone):\n"
                "    return max(0, cone - 8)\n"
            ),
            "src/kiln/cycle.py": (
                "import kiln.controller as dial\n\n"
                "def firing_cycle(cone, batches):\n"
                "    peak = dial.limit_heat(1000 + 30 * cone)\n"
                "    return [peak] * batches\n"
            ),
            "src/kiln/controller.py": (
                "def limit_heat(celsius):\n"
                "    return min(celsius, 1280)\n"
            ),
        },
    ),
    "Y07": (
        "freight", "Trace calls from `crate_mass` to `net_mass`.",
        "freight.bulk:crate_mass",
        {
            "src/freight/crate.py": (
                "from freight.scale import net_mass as deduct\n\n"
                "def crate_mass(gross, tare):\n"
                "    return deduct(gross, tare)\n"
            ),
            "src/freight/bulk.py": (
                "from .scale import net_mass\n\n"
                "def crate_mass(weights, tare):\n"
                "    return weigh_stack(sum(weights), len(weights), tare)\n\n"
                "def weigh_stack(total, count, tare):\n"
                "    return net_mass(total, count * tare)\n"
            ),
            "src/freight/scale.py": (
                "def net_mass(gross, packaging):\n"
                "    return max(0, gross - packaging)\n"
            ),
        },
    ),
    "Y08": (
        "clockwork", "Trace calls from `window_start` to `snap_minute`.",
        "clockwork.weekly:window_start",
        {
            "src/clockwork/window.py": (
                "from .ticks import snap_minute\n\n"
                "def window_start(seconds):\n"
                "    return snap_minute(seconds)\n"
            ),
            "src/clockwork/weekly.py": (
                "from . import calendar\n\n"
                "def window_start(day, hour):\n"
                "    return calendar.next_slot(day % 7, hour)\n"
            ),
            "src/clockwork/calendar.py": (
                "from .ticks import offset\n\n"
                "def next_slot(day, hour):\n"
                "    return offset(day * 24 + hour)\n"
            ),
            "src/clockwork/ticks.py": (
                "def offset(hours):\n"
                "    return snap_minute(hours * 3600 + 90)\n\n"
                "def snap_minute(seconds):\n"
                "    return seconds - seconds % 60\n"
            ),
        },
    ),
    "Y11": (
        "harvest", "Trace calls from `estimate_yield` to `weigh_crop`.",
        "harvest.scales:estimate_yield",
        {
            "src/harvest/yield_estimate.py": (
                "from harvest.weigh import weigh_sample\n\n"
                "def estimate_yield(samples, area):\n"
                "    return area * weigh_sample(samples)\n"
            ),
            "src/harvest/weigh.py": (
                "def weigh_sample(samples):\n"
                "    return sum(samples) / max(1, len(samples))\n"
            ),
            "src/harvest/scales.py": (
                "from .ledger import weigh_crop\n\n"
                "def estimate_yield(crates, area):\n"
                "    if area <= 0:\n"
                "        raise ValueError('area')\n"
                "    return weigh_crop(crates) / area\n"
            ),
            "src/harvest/ledger.py": (
                "def weigh_crop(crates):\n"
                "    return sum(crates)\n"
            ),
        },
    ),
    "Y12": (
        "heliostat", "Trace calls from `panel_output` to `derate_power`.",
        "heliostat.inverter:panel_output",
        {
            "src/heliostat/inverter.py": (
                "from heliostat import losses as loss\n\n"
                "def panel_output(watts, shade):\n"
                "    return loss.derate_power(watts, shade)\n"
            ),
            "src/heliostat/losses.py": (
                "def derate_power(watts, shade):\n"
                "    return watts * (1 - min(1, max(0, shade)))\n"
            ),
            "src/heliostat/panel_output.py": (
                "from .power import nominal_power\n\n"
                "def panel_output(volts, amps):\n"
                "    return nominal_power(volts, amps) * efficiency(volts)\n\n"
                "def efficiency(volts):\n"
                "    return 0.9 if volts < 18 else 0.95\n"
            ),
            "src/heliostat/power.py": (
                "def nominal_power(volts, amps):\n"
                "    return volts * amps\n"
            ),
        },
    ),
    "Y15": (
        "weaving", "Trace calls from `warp_length` to `allow_shrinkage`.",
        "weaving.sample:warp_length",
        {
            "src/weaving/loom.py": (
                "from .cloth import allow_shrinkage\n\n"
                "def warp_length(panels, waste):\n"
                "    return allow_shrinkage(sum(panels)) + waste\n"
            ),
            "src/weaving/sample.py": (
                "from . import cloth\n\n"
                "def warp_length(swatches, margin):\n"
                "    return sum(cloth.allow_shrinkage(s + margin) for s in swatches)\n"
            ),
            "src/weaving/cloth.py": (
                "def allow_shrinkage(length):\n"
                "    return length * 1.08\n"
            ),
        },
    ),
    "Y16": (
        "raster", "Trace calls from `pack_pixel` to `clip_channel`.",
        "raster.mono:pack_pixel",
        {
            "src/raster/mono.py": (
                "def pack_pixel(lightness):\n"
                "    return (clip_channel(lightness),) * 3\n\n"
                "def clip_channel(value):\n"
                "    return min(255, max(0, value))\n"
            ),
            "src/raster/rgb.py": (
                "from .mono import clip_channel as clip\n\n"
                "def pack_pixel(red, green, blue):\n"
                "    return clip(red), clip(green), clip(blue)\n"
            ),
        },
    ),
    "Y19": (
        "milling", "Trace calls from `sack_count` to `flour_mass`.",
        "milling.rye:sack_count",
        {
            "src/milling/rye.py": (
                "from .packing import full_sacks\n\n"
                "def sack_count(grain):\n"
                "    return full_sacks(grain, 0.8, 10)\n"
            ),
            "src/milling/wheat.py": (
                "import milling.packing as bags\n\n"
                "def sack_count(lots):\n"
                "    return bags.full_sacks(sum(lots), 0.7, 25)\n"
            ),
            "src/milling/packing.py": (
                "from .mill import flour_mass\n\n"
                "def full_sacks(weight, recovery, capacity):\n"
                "    return flour_mass(weight, recovery) // capacity\n"
            ),
            "src/milling/mill.py": (
                "def flour_mass(weight, recovery):\n"
                "    return weight * recovery\n"
            ),
        },
    ),
    "Y20": (
        "cider", "Trace calls from `bottle_batch` to `reserve_loss`.",
        "cider.sparkling:bottle_batch",
        {
            "src/cider/still.py": (
                "from .tank import reserve_loss\n\n"
                "def bottle_batch(litres):\n"
                "    return fill(litres, 0.75)\n\n"
                "def fill(volume, size):\n"
                "    return reserve_loss(volume) // size\n"
            ),
            "src/cider/sparkling.py": (
                "from .tank import settle\n\n"
                "def bottle_batch(litres):\n"
                "    return ferment(litres) // 0.33\n\n"
                "def ferment(volume):\n"
                "    return settle(volume * 0.98)\n"
            ),
            "src/cider/tank.py": (
                "def settle(volume):\n"
                "    return reserve_loss(max(0, volume - 1))\n\n"
                "def reserve_loss(volume):\n"
                "    return volume * 0.95\n"
            ),
        },
    ),
    "Y23": (
        "beacon", "Trace calls from `send_frame` to `encode_word`.",
        "beacon.wire:send_frame",
        {
            "src/beacon/radio.py": (
                "from . import bits\n\n"
                "def send_frame(word):\n"
                "    return bits.encode_word(word)\n"
            ),
            "src/beacon/wire.py": (
                "from .digits import encode_word as pack\n\n"
                "def send_frame(word):\n"
                "    return envelope(word)\n\n"
                "def envelope(payload):\n"
                "    return '[' + pack(payload) + ']'\n"
            ),
            "src/beacon/bits.py": (
                "def encode_word(value):\n"
                "    return value >> 8, value & 255\n"
            ),
            "src/beacon/digits.py": (
                "def encode_word(value):\n"
                "    return f'{value:04x}'\n"
            ),
        },
    ),
    "Y24": (
        "typeset", "Trace calls from `lay_title` to `measure_text`.",
        "typeset.outline:lay_title",
        {
            "src/typeset/outline.py": (
                "from .fixed import measure_text\n\n"
                "def lay_title(title):\n"
                "    return '<h1>' + title + '</h1>'\n\n"
                "def indent(label):\n"
                "    return measure_text(label) + 4\n"
            ),
            "src/typeset/fixed.py": (
                "def measure_text(text):\n"
                "    return 8 * len(text)\n"
            ),
            "src/typeset/page.py": (
                "import typeset.font as face\n\n"
                "def lay_title(title):\n"
                "    return (600 - face.measure_text(title)) // 2\n"
            ),
            "src/typeset/font.py": (
                "def measure_text(text):\n"
                "    return sum(4 if ch == ' ' else 9 for ch in text)\n"
            ),
        },
    ),
    "Y27": (
        "basket", "Trace calls from `pick_fruit` to `count_ripe`.",
        None,
        {
            "src/basket/market.py": (
                "from .grading import count_ripe\n\n"
                "def pick_fruit(scores):\n"
                "    return count_ripe(scores, 80)\n"
            ),
            "src/basket/farm.py": (
                "from . import grading\n\n"
                "def pick_fruit(scores):\n"
                "    return grading.ready(scores)\n"
            ),
            "src/basket/sorter.py": (
                "def pick_fruit(scores):\n"
                "    return max(scores)\n"
            ),
            "src/basket/grading.py": (
                "def ready(scores):\n"
                "    return count_ripe(scores, 90) > 0\n\n"
                "def count_ripe(scores, minimum):\n"
                "    return sum(score >= minimum for score in scores)\n"
            ),
        },
    ),
    "Y28": (
        "mint", "Trace calls from `issue_roll` to `stamp_coin`.",
        "mint.counter:issue_roll",
        {
            "src/mint/counter.py": (
                "def issue_roll(count):\n"
                "    return count // 50, count % 50\n"
            ),
            "src/mint/press.py": (
                "from .die import stamp_coin\n\n"
                "def issue_roll(count):\n"
                "    return [stamp_coin('brass')] * count\n"
            ),
            "src/mint/die.py": (
                "def stamp_coin(metal):\n"
                "    return metal, 'leaf'\n"
            ),
        },
    ),
    "Y31": (
        "aviary", "Trace calls from `ring_bird` to `record_flight`.",
        None,
        {
            "src/aviary/bands.py": (
                "from .register import tag_number\n\n"
                "def ring_bird(year, serial):\n"
                "    return tag_number(year, serial)\n"
            ),
            "src/aviary/register.py": (
                "def tag_number(year, serial):\n"
                "    return year * 10000 + serial\n\n"
                "def record_flight(tag, distance):\n"
                "    return dict(band=tag, km=distance)\n"
            ),
        },
    ),
    "Y32": (
        "lichen", "Delete the sample file.",
        None,
        {
            "src/lichen/sample.py": (
                "def patch_area(width, height):\n"
                "    return width * height\n"
            ),
        },
    ),
}


# Old source for the modules that changed between the two mint snapshots.
_PREVIOUS = {
    "Y28": {
        "src/mint/counter.py": (
            "from .die import stamp_coin\n\n"
            "def issue_roll(count):\n"
            "    return [stamp_coin('silver')] * count\n"
        ),
        "src/mint/press.py": (
            "def issue_roll(count):\n"
            "    return count * 5\n"
        ),
    },
}


def sample(key):
    """Return fresh snapshots so a caller cannot modify another run's inputs."""
    require(key in _PROJECTS, "unknown_generalization_fixture")
    project, query, route, files = _PROJECTS[key]
    seed = {**files, **_PREVIOUS[key]} if key in _PREVIOUS else None
    return dict(project=project, files=dict(files), query=query, route=route, seed=seed)
