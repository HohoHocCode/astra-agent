"""Literal Python sources for the transfer check. Index these projects as text."""


_PROJECTS = {
    "G03": ("teacaddy", "Trace calls from `pack` to `portion`.", {
        "tin": (
            "def pack():\n    return portion(), label()\n"
            "def portion():\n    return 6 * serving()\n"
            "def serving():\n    return 3\n"
            "def label():\n    return 'black tea', lot()\n"
            "def lot():\n    return 18\n"
        ),
    }),
    "G04": ("glazeworks", "Trace calls from `fire` to `harden`.", {
        "kiln": (
            "from glazeworks.clay import harden\n"
            "def fire():\n    return harden(warm())\n"
            "def warm():\n    return 920\n"
        ),
        "clay": (
            "def harden(heat):\n    return heat >= threshold()\n"
            "def threshold():\n    return 900\n"
        ),
    }),
    "G05": ("linenpress", "Trace calls from `finish` to `fold`.", {
        "sheets": (
            "from linenpress.table import fold\n"
            "def finish():\n    return fold(width())\n"
            "def width():\n    return 120\n"
        ),
        "table": "def fold(span):\n    return span // 2\n",
        "ribbon": (
            "def finish():\n    return trim()\n"
            "def trim():\n    return 'straight'\n"
        ),
    }),
    "G06": ("windchart", "Trace calls from `issue` to `stamp`.", {
        "bulletin": (
            "from windchart.mast import bearing, speed, station\n"
            "def issue():\n    return stamp(), bearing(), speed()\n"
            "def stamp():\n    return station(), day()\n"
            "def day():\n    return 'Monday'\n"
        ),
        "mast": (
            "def bearing():\n    return 'NW'\n"
            "def speed():\n    return 14\n"
            "def station():\n    return 'ridge'\n"
        ),
    }),
    "G07": ("bellcast", "Trace calls from `ring` to `strike`.", {
        "tower": (
            "from bellcast.bronze import mass\n"
            "def ring():\n    return strike(), delay()\n"
            "def strike():\n    return mass() * 2\n"
            "def delay():\n    return mass() // 3\n"
        ),
        "bronze": "def mass():\n    return 36\n",
        "door": (
            "def ring():\n    return chime(), pause()\n"
            "def chime():\n    return 'ding'\n"
            "def pause():\n    return 2\n"
        ),
    }),
    "G08": ("reefpost", "Trace calls from `send` to `dispatch`.", {
        "boat": (
            "from reefpost.harbor import dispatch\n"
            "from reefpost.weather import tide\n"
            "def send():\n    return dispatch(tide())\n"
        ),
        "harbor": (
            "def dispatch(level):\n    return dock(), level\n"
            "def dock():\n    return 'east'\n"
        ),
        "weather": "def tide():\n    return 5\n",
        "drone": (
            "from reefpost.harbor import dispatch\n"
            "def send():\n    return dispatch(altitude())\n"
            "def altitude():\n    return limit() - 10\n"
            "def limit():\n    return 80\n"
        ),
    }),
    "G11": ("seedtray", "Trace calls from `sow` to `bury`.", {
        "bed": (
            "from seedtray.soil import bury\n"
            "def sow():\n    return soak(), plant()\n"
            "def soak():\n    return 'damp'\n"
            "def plant():\n    return bury(2)\n"
        ),
        "soil": "def bury(depth):\n    return -depth\n",
    }),
    "G12": ("reednest", "Trace calls from `build` to `knot`.", {
        "nest": (
            "from reednest.rim import weave\n"
            "def build():\n    return weave(stems())\n"
            "def stems():\n    return 9\n"
        ),
        "rim": (
            "from reednest.cord import bind\n"
            "def weave(count):\n    return bind(count * 2)\n"
        ),
        "cord": (
            "def bind(length):\n    return knot(), length\n"
            "def knot():\n    return 'square'\n"
        ),
    }),
    "G13": ("quartzbench", "Trace calls from `finish` to `wash`.", {
        "stone": (
            "def finish():\n    return polish(), inspect()\n"
            "def inspect():\n    return clarity(), weight()\n"
            "def clarity():\n    return 'clear'\n"
            "def weight():\n    return 35\n"
            "def polish():\n    return wash(), buff()\n"
            "def wash():\n    return 'clean'\n"
            "def buff():\n    return 'smooth'\n"
        ),
    }),
    "G14": ("trailbook", "Trace calls from `publish` to `ink`.", {
        "guide": (
            "from trailbook.page import caption, sketch\n"
            "def publish():\n    return caption(), sketch(), price()\n"
            "def price():\n    return 8\n"
        ),
        "page": (
            "from trailbook.press import ink\n"
            "def caption():\n    return ink('summit')\n"
            "def sketch():\n    return ink(line())\n"
            "def line():\n    return 'ridge'\n"
        ),
        "press": "def ink(mark):\n    return 'green', mark\n",
    }),
    "G15": ("dairyhouse", "Trace calls from `fill` to `steam`.", {
        "jug": (
            "def fill():\n    return volume(), lid()\n"
            "def volume():\n    return 450\n"
            "def lid():\n    return 'blue'\n"
        ),
        "vat": (
            "from dairyhouse.heat import warm\n"
            "def fill():\n    return culture()\n"
            "def culture():\n    return warm(), starter()\n"
            "def starter():\n    return 'kefir'\n"
        ),
        "heat": (
            "def warm():\n    return steam() + offset()\n"
            "def steam():\n    return 38\n"
            "def offset():\n    return 1\n"
        ),
    }),
    "G16": ("snowpost", "Trace calls from `predict` to `score`.", {
        "forecast": (
            "from snowpost.field import sample\n"
            "from snowpost.records import history\n"
            "def predict():\n    return sample(), history()\n"
        ),
        "field": (
            "from snowpost.scale import score\n"
            "def sample():\n    return estimate(depth())\n"
            "def depth():\n    return 24\n"
            "def estimate(cm):\n    return score(cm * 2)\n"
        ),
        "records": (
            "from snowpost.scale import score\n"
            "def history():\n    return score(average())\n"
            "def average():\n    return 31\n"
        ),
        "scale": (
            "def score(cm):\n    return cm / baseline()\n"
            "def baseline():\n    return 40\n"
        ),
    }),
    "G19": ("waxleaf", "Trace calls from `seal` to `imprint`.", {
        "envelope": (
            "from waxleaf.wax import drip, press\n"
            "def seal():\n    return fold(), drip(), press()\n"
            "def fold():\n    return crease(), tuck()\n"
            "def crease():\n    return 'edge'\n"
            "def tuck():\n    return True\n"
        ),
        "wax": (
            "def drip():\n    return melt(), tint()\n"
            "def melt():\n    return 63\n"
            "def tint():\n    return 'umber'\n"
            "def press():\n    return imprint(), tint()\n"
            "def imprint():\n    return 'ivy'\n"
        ),
    }),
    "G20": ("dottedmap", "Trace calls from `draw` to `pin`.", {
        "sheet": (
            "from dottedmap.legend import scale, title\n"
            "def draw():\n    return scale(), title()\n"
        ),
        "legend": (
            "def scale():\n    return 500\n"
            "def title():\n    return region(), year()\n"
            "def region():\n    return 'bay'\n"
            "def year():\n    return 1975\n"
        ),
        "route": (
            "from dottedmap.legend import region\n"
            "def draw():\n    return grid(), waypoints(), region()\n"
            "def grid():\n    return axes(), ticks()\n"
            "def axes():\n    return 'NE'\n"
            "def ticks():\n    return 10\n"
            "def waypoints():\n    return mark(4)\n"
            "def mark(n):\n    return pin(n)\n"
            "def pin(n):\n    return 'pier', n\n"
        ),
    }),
    "G21": ("ciderfall", "Trace calls from `serve` to `pour`.", {
        "tap": (
            "from ciderfall.cellar import pour\n"
            "def serve():\n    return chill(), pour(), garnish()\n"
            "def chill():\n    return ice(), glass()\n"
            "def ice():\n    return 2\n"
            "def glass():\n    return 'tall'\n"
            "def garnish():\n    return 'peel'\n"
        ),
        "flask": (
            "from ciderfall.cellar import pour\n"
            "def serve():\n    return rinse(), refill()\n"
            "def rinse():\n    return 'clear'\n"
            "def refill():\n    return pour(), cork()\n"
            "def cork():\n    return True\n"
        ),
        "cellar": "def pour():\n    return 'dry cider'\n",
    }),
    "G22": ("boardwalk", "Trace calls from `guide` to `cross`.", {
        "trail": (
            "from boardwalk.dunes import climb, circle\n"
            "from boardwalk.river import ford\n"
            "def guide():\n    return climb(), ford(), circle(), rest()\n"
            "def rest():\n    return 'bench'\n"
        ),
        "dunes": (
            "def climb():\n    return steps(), sand()\n"
            "def circle():\n    return sand(), wind()\n"
            "def steps():\n    return 37\n"
            "def sand():\n    return 'soft'\n"
            "def wind():\n    return 8\n"
        ),
        "river": (
            "from boardwalk.bridge import cross\n"
            "def ford():\n    return gauge(), detour()\n"
            "def gauge():\n    return 9\n"
            "def detour():\n    return cross(), distance()\n"
            "def distance():\n    return 300\n"
        ),
        "bridge": "def cross():\n    return 'west bank'\n",
    }),
    "G23": ("clovermill", "Trace calls from `grind` to `sift`.", {
        "grain": (
            "def grind():\n    return husk(), crush()\n"
            "def husk():\n    return 'bran'\n"
            "def crush():\n    return 'meal'\n"
        ),
        "spice": (
            "def grind():\n    return roast(), pound(), cool()\n"
            "def roast():\n    return 140\n"
            "def pound():\n    return strokes(), pressure()\n"
            "def strokes():\n    return 8\n"
            "def pressure():\n    return 'light'\n"
            "def cool():\n    return 23\n"
        ),
        "flour": (
            "def grind():\n    return roller(), stone()\n"
            "def roller():\n    return sift(), grade()\n"
            "def stone():\n    return grade(), sift()\n"
            "def sift():\n    return 'fine'\n"
            "def grade():\n    return 2\n"
        ),
    }),
    "G24": ("lanternbay", "Trace calls from `light` to `ignite`.", {
        "lamp": (
            "from lanternbay.fuel import feed, test_wick\n"
            "from lanternbay.shade import open_vent, rotate\n"
            "def light():\n    return open_vent(), rotate(), test_wick(), feed()\n"
        ),
        "fuel": (
            "from lanternbay.spark import ignite\n"
            "def feed():\n    return check_oil(), start_flame()\n"
            "def start_flame():\n    return ignite(check_oil())\n"
            "def test_wick():\n    return length(), check_oil()\n"
            "def check_oil():\n    return 22\n"
            "def length():\n    return 5\n"
        ),
        "shade": (
            "def open_vent():\n    return hinge(), air()\n"
            "def rotate():\n    return hinge() * 2\n"
            "def hinge():\n    return 15\n"
            "def air():\n    return 'still'\n"
        ),
        "spark": (
            "def ignite(oil):\n    return oil > minimum()\n"
            "def minimum():\n    return 3\n"
        ),
        "torch": (
            "from lanternbay.shade import air\n"
            "def light():\n    return air(), glow()\n"
            "def glow():\n    return 12\n"
        ),
    }),
    "G27": ("copperdial", "Trace calls from `readout` to `calibrate`.", {
        "scale": (
            "def readout():\n    return calibrate(weight())\n"
            "def calibrate(raw):\n    return raw - 1\n"
            "def weight():\n    return 17\n"
        ),
        "gauge": (
            "def readout():\n    return needle(), units()\n"
            "def needle():\n    return calibrate(90)\n"
            "def calibrate(angle):\n    return angle / span()\n"
            "def span():\n    return 180\n"
            "def units():\n    return 'bar'\n"
        ),
    }),
    "G28": ("riverglass", "Trace calls from `collect` to `polish`.", {
        "bank": (
            "def collect():\n    return shells(), pebbles()\n"
            "def shells():\n    return 'white'\n"
            "def pebbles():\n    return 'grey'\n"
        ),
        "studio": (
            "from riverglass.bank import collect\n"
            "def polish():\n    return tumble(collect())\n"
            "def tumble(items):\n    return items, grit()\n"
            "def grit():\n    return 60\n"
        ),
    }),
    "G29": ("stargrove", "Trace calls from `count` to `record`.", {
        "stars": (
            "def count():\n    return bright(), dim()\n"
            "def bright():\n    return 19\n"
            "def dim():\n    return 40\n"
        ),
        "trees": (
            "def count():\n    return canopy() + seedlings()\n"
            "def canopy():\n    return 6\n"
            "def seedlings():\n    return 12\n"
            "def record():\n    return count(), year()\n"
            "def year():\n    return 2017\n"
        ),
        "journal": (
            "from stargrove.stars import bright\n"
            "def record():\n    return bright(), site()\n"
            "def site():\n    return 'north'\n"
        ),
    }),
    "G30": ("loftgarden", "Trace calls from `water` to `drain`.", {
        "pots": (
            "from loftgarden.pipe import flush\n"
            "def water():\n    return flush(), mist()\n"
            "def mist():\n    return 'spray'\n"
        ),
        "pipe": (
            "def flush():\n    return drain(), valve()\n"
            "def drain():\n    return 'empty'\n"
            "def valve():\n    return 'closed'\n"
        ),
        "roof": (
            "def water():\n    return rain()\n"
            "def rain():\n    return 14\n"
            "def drain():\n    return rain() / area()\n"
            "def area():\n    return 7\n"
        ),
        "tank": "def drain():\n    return 0\n",
    }),
    "G31": ("cabinbell", "Run `announce` and trace calls to `chime`.", {
        "clock": (
            "def announce():\n    return chime(hour())\n"
            "def chime(times):\n    return 'ding' * times\n"
            "def hour():\n    return 8\n"
        ),
    }),
    "G32": ("plumcrate", "Edit `sort_fruit` to call `weigh`.", {
        "basket": (
            "from plumcrate.counter import weigh\n"
            "def sort_fruit():\n    return color(), grade()\n"
            "def color():\n    return 'purple'\n"
            "def grade():\n    return weigh() > 20\n"
        ),
        "counter": (
            "def weigh():\n    return gross() - tare()\n"
            "def gross():\n    return 74\n"
            "def tare():\n    return 40\n"
        ),
    }),
    "G35": ("mapleline", "Trace calls from `bottle` to `cap`.", {
        "syrup": (
            "def bottle():\n    return density(), shade(), batch()\n"
            "def density():\n    return 66\n"
            "def shade():\n    return 'amber'\n"
            "def batch():\n    return 27\n"
        ),
        "vinegar": (
            "def bottle():\n    return acidity(), scent()\n"
            "def acidity():\n    return 5\n"
            "def scent():\n    return 'apple'\n"
        ),
        "juice": (
            "from mapleline.line import close_bottle\n"
            "def bottle():\n    return close_bottle(), volume()\n"
            "def volume():\n    return 350\n"
        ),
        "line": (
            "def close_bottle():\n    return cap(), seal_band()\n"
            "def cap():\n    return 'steel'\n"
            "def seal_band():\n    return 'blue'\n"
        ),
        "sap": (
            "def bottle():\n    return source(), purity()\n"
            "def source():\n    return 'field'\n"
            "def purity():\n    return 98\n"
        ),
    }),
    "G36": ("redkite", "Trace calls from `launch` to `unwind`.", {
        "delta": (
            "def launch():\n    return frame(), cloth(), tail(), mass()\n"
            "def frame():\n    return 'bamboo'\n"
            "def cloth():\n    return 'cotton'\n"
            "def tail():\n    return 50\n"
            "def mass():\n    return 190\n"
        ),
        "diamond": (
            "from redkite.reel import release\n"
            "def launch():\n    return lift(), tension(), angle()\n"
            "def lift():\n    return release(12)\n"
            "def tension():\n    return 4\n"
            "def angle():\n    return 32\n"
        ),
        "reel": (
            "def release(turns):\n    return unwind(turns), slack()\n"
            "def unwind(turns):\n    return turns * radius()\n"
            "def radius():\n    return 6\n"
            "def slack():\n    return 10\n"
        ),
        "foil": (
            "def launch():\n    return span(), vent(), line()\n"
            "def span():\n    return 80\n"
            "def vent():\n    return 'wide'\n"
            "def line():\n    return strand(), length()\n"
            "def strand():\n    return 'nylon'\n"
            "def length():\n    return 200\n"
        ),
    }),
    "G39": ("marblehall", "Trace calls from `admit` to `stamp`.", {
        "balcony": (
            "def admit():\n    return row(), seat(), view()\n"
            "def row():\n    return 'F'\n"
            "def seat():\n    return 12\n"
            "def view():\n    return 'side'\n"
        ),
        "gallery": (
            "def admit():\n    return stamp(), floor()\n"
            "def stamp():\n    return 'circle'\n"
            "def floor():\n    return 2\n"
        ),
        "recital": (
            "from marblehall.ticket import validate\n"
            "def admit():\n    return usher(), validate(), aisle()\n"
            "def usher():\n    return 6\n"
            "def aisle():\n    return 'left'\n"
        ),
        "ticket": (
            "def validate():\n    return stamp(), serial()\n"
            "def stamp():\n    return 'star'\n"
            "def serial():\n    return 3724\n"
        ),
        "lobby": (
            "def admit():\n    return queue(), limit()\n"
            "def queue():\n    return 3\n"
            "def limit():\n    return 30\n"
            "def stamp():\n    return queue(), 'triangle'\n"
        ),
    }),
    "G40": ("mistport", "Trace calls from `arrive` to `dock`.", {
        "liner": (
            "def arrive():\n    return berth(), pilot()\n"
            "def berth():\n    return 'south'\n"
            "def pilot():\n    return 8\n"
            "def dock():\n    return berth(), length()\n"
            "def length():\n    return 230\n"
        ),
        "barge": (
            "from mistport.locks import approach\n"
            "def arrive():\n    return signal(), approach(), draft()\n"
            "def signal():\n    return 'green'\n"
            "def draft():\n    return 3\n"
        ),
        "locks": (
            "def approach():\n    return gate(), depth()\n"
            "def depth():\n    return 7\n"
            "def gate():\n    return dock(), mooring()\n"
            "def mooring():\n    return 'chain'\n"
            "def dock():\n    return 'inner basin'\n"
        ),
        "ferry": (
            "def arrive():\n    return passengers(), cars(), ramp()\n"
            "def passengers():\n    return 94\n"
            "def cars():\n    return 21\n"
            "def ramp():\n    return 'down'\n"
        ),
        "tug": (
            "def arrive():\n    return rope(), horn()\n"
            "def rope():\n    return 50\n"
            "def horn():\n    return 'low'\n"
        ),
        "yard": (
            "from mistport.tug import arrive\n"
            "def dock():\n    return arrive(), crew()\n"
            "def crew():\n    return 4\n"
        ),
    }),
    "G43": ("saffronpot", "Trace calls from `cook` to `infuse`.", {
        "stock": (
            "def cook():\n    return broth(), herbs(), salt()\n"
            "def broth():\n    return 'vegetable'\n"
            "def herbs():\n    return 'thyme'\n"
            "def salt():\n    return 4\n"
        ),
        "bread": (
            "def cook():\n    return oven(), timer()\n"
            "def oven():\n    return 220\n"
            "def timer():\n    return 28\n"
        ),
        "rice": (
            "from saffronpot.spice import bloom\n"
            "def cook():\n    return simmer()\n"
            "def simmer():\n    return bloom(), steam(), stir()\n"
            "def steam():\n    return 12\n"
            "def stir():\n    return 'gentle'\n"
        ),
        "spice": (
            "def bloom():\n    return grind(), heat(), infuse(), strain()\n"
            "def grind():\n    return 'fine'\n"
            "def heat():\n    return 75\n"
            "def infuse():\n    return 'golden'\n"
            "def strain():\n    return 'clear'\n"
        ),
    }),
    "G44": ("brassband", "Trace calls from `perform` to `accent`.", {
        "cornet": (
            "from brassband.phrase import solo\n"
            "def perform():\n    return breathe(), solo(), bow()\n"
            "def breathe():\n    return 2\n"
            "def bow():\n    return 'short'\n"
        ),
        "tuba": (
            "def perform():\n    return pulse(), rest(), cue()\n"
            "def pulse():\n    return 72\n"
            "def rest():\n    return 4\n"
            "def cue():\n    return 'baton'\n"
        ),
        "horn": (
            "def perform():\n    return sustain(), fade()\n"
            "def sustain():\n    return 8\n"
            "def fade():\n    return 'soft'\n"
        ),
        "phrase": (
            "from brassband.articulation import lift, slur, accent\n"
            "def solo():\n    return opening(), ending()\n"
            "def opening():\n    return lift(), slur(), accent()\n"
            "def ending():\n    return accent(), lift()\n"
        ),
        "articulation": (
            "def lift():\n    return 1\n"
            "def slur():\n    return 'smooth'\n"
            "def accent():\n    return 'strong'\n"
        ),
        "bugle": (
            "def perform():\n    return signal(), pause(), echo(), stop()\n"
            "def signal():\n    return 'dawn'\n"
            "def pause():\n    return 3\n"
            "def echo():\n    return 'faint'\n"
            "def stop():\n    return True\n"
        ),
    }),
    "G47": ("woolwick", "Trace calls from `assemble` to `fasten`.", {
        "scarf": (
            "def assemble():\n    return fringe(), stripes(), hem()\n"
            "def fringe():\n    return 5\n"
            "def stripes():\n    return 3\n"
            "def hem():\n    return 'rolled'\n"
        ),
        "coat": (
            "from woolwick.trim import collar, cuffs, pockets\n"
            "def assemble():\n    return lining(), trim(), sizing()\n"
            "def lining():\n    return fabric(), color()\n"
            "def fabric():\n    return 'silk'\n"
            "def color():\n    return 'navy'\n"
            "def trim():\n    return collar(), cuffs(), pockets()\n"
            "def sizing():\n    return chest(), sleeve()\n"
            "def chest():\n    return 96\n"
            "def sleeve():\n    return 62\n"
        ),
        "trim": (
            "def collar():\n    return fold(), press()\n"
            "def cuffs():\n    return press(), fasten()\n"
            "def pockets():\n    return fold(), sew()\n"
            "def fold():\n    return 2\n"
            "def press():\n    return 'flat'\n"
            "def fasten():\n    return 'button'\n"
            "def sew():\n    return 'backstitch'\n"
        ),
        "hood": (
            "def assemble():\n    return cord(), brim()\n"
            "def cord():\n    return 'braid'\n"
            "def brim():\n    return 6\n"
        ),
    }),
    "G48": ("hedgerow", "Trace calls from `harvest` to `strain`.", {
        "berry": (
            "def harvest():\n    return pick(), sort_crop(), weigh()\n"
            "def pick():\n    return 'ripe'\n"
            "def sort_crop():\n    return 'red'\n"
            "def weigh():\n    return 240\n"
        ),
        "hive": (
            "from hedgerow.shed import inspect, press, spin\n"
            "def harvest():\n    return frames(), extract()\n"
            "def frames():\n    return comb(), cells(), wax()\n"
            "def comb():\n    return 10\n"
            "def cells():\n    return 350\n"
            "def wax():\n    return 'white'\n"
            "def extract():\n    return inspect(), spin(), press()\n"
        ),
        "shed": (
            "from hedgerow.filter import strain\n"
            "def inspect():\n    return aroma(), moisture(), clarity()\n"
            "def spin():\n    return speed(), strain()\n"
            "def press():\n    return strain(), clarity(), yield_weight()\n"
            "def aroma():\n    return 'lime'\n"
            "def moisture():\n    return 16\n"
            "def clarity():\n    return 'clear'\n"
            "def speed():\n    return 300\n"
            "def yield_weight():\n    return 8\n"
        ),
        "filter": (
            "def strain():\n    return mesh(), jar()\n"
            "def mesh():\n    return 120\n"
            "def jar():\n    return 450\n"
        ),
        "herb": (
            "def harvest():\n    return clip(), dry()\n"
            "def clip():\n    return 'sprigs'\n"
            "def dry():\n    return shade(), duration()\n"
            "def shade():\n    return True\n"
            "def duration():\n    return 7\n"
        ),
        "nut": (
            "def harvest():\n    return crack(), hull(), bag()\n"
            "def crack():\n    return 24\n"
            "def hull():\n    return 'thin'\n"
            "def bag():\n    return 'linen'\n"
        ),
    }),
}


def sample(key):
    package, query, modules = _PROJECTS[key]
    return {
        "project": package,
        "query": query,
        "files": {f"src/{package}/{name}.py": body for name, body in modules.items()},
    }
