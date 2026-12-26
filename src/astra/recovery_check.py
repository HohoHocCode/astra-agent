"""Independent read-only Python snapshots for the recovery check partition."""
from .protocol import require


# Modules are data. The repository index reads their source without importing them.
_PROJECTS = {
    "Z03": ("invoices", "Trace calls from `render` to `compress`.", {
        "render": """def heading(number):
    return f'Invoice {number}'

def totals(items):
    return sum(items)

def render(number, items):
    return heading(number), totals(items)
""",
        "portable": """def compress(lines):
    return [line for line in lines if line]

def render(number, items):
    return compress([number, *items])
""",
    }),
    "Z04": ("rainfall", "Trace calls from `collect` to `archive`.", {
        "collect": """from .gauges import north as upper, south as lower

def collect(readings):
    return {'north': upper(readings), 'south': lower(readings)}
""",
        "gauges": """def north(readings):
    return readings[0]

def south(readings):
    return readings[-1]
""",
        "daily": """def collect(readings):
    return archive(sum(readings))

def archive(total):
    return {'rain_mm': total}
""",
    }),
    "Z07": ("picklist", "Trace calls from `prepare` to `reserve`.", {
        "prepare": """def availability(stock):
    return sum(stock)

def reserve(stock, units):
    return stock[0] - units

def fulfill(stock, units):
    return reserve(stock, units)

def prepare(stock, units):
    if availability(stock) < units:
        return None
    return fulfill(stock, units)
""",
        "display": """def prepare(stock, units):
    return {'available': sum(stock), 'requested': units}
""",
    }),
    "Z08": ("trailmap", "Trace calls from `survey` to `project`.", {
        "survey": """from . import grid

def bounds(points):
    return min(points), max(points)

def survey(points):
    return bounds(points), grid.convert(points)
""",
        "grid": """def project(x, y):
    return x * 10, y * 10

def convert(points):
    return [project(x, y) for x, y in points]
""",
        "notebook": """def survey(points):
    return {'count': len(points)}
""",
    }),
    "Z11": ("bindings", "Trace calls from `bind` to `stamp`.", {
        "bind": """def covers(pages):
    return pages[0], pages[-1]

def folios(pages):
    return len(pages) // 2

def spine(pages):
    return len(pages) * 0.08

def bind(pages):
    return covers(pages), spine(pages), folios(pages)
""",
        "press": """def bind(pages):
    return seal(pages[-1])

def seal(page):
    return stamp(page, 'bound')

def stamp(page, mark):
    return page, mark
""",
    }),
    "Z12": ("rehearsal", "Trace calls from `arrange` to `book`.", {
        "arrange": """from .calendar import hold

def capacity(room):
    return room['seats']

def duration(slot):
    return slot[1] - slot[0]

def preview(room, slot):
    return capacity(room), duration(slot)

def arrange(room, slot):
    if room['tentative']:
        return preview(room, slot)
    return hold(room, slot)
""",
        "calendar": """def hold(room, slot):
    return book(room['name'], slot)

def book(name, slot):
    return {name: slot}
""",
    }),
    "Z15": ("windsock", "Trace calls from `report` to `broadcast`.", {
        "report": """from .stats import summary

def report(samples):
    return summary(samples)
""",
        "stats": """def average(samples):
    return sum(samples) / len(samples)

def peak(samples):
    return max(samples)

def summary(samples):
    return {'mean': average(samples), 'peak': peak(samples)}
""",
        "radio": """def broadcast(speed):
    return f'Wind {speed} knots'

def report(samples):
    return broadcast(samples[-1])
""",
    }),
    "Z16": ("orchard", "Trace calls from `sort_fruit` to `crate`.", {
        "sort_fruit": """def blemishes(fruit):
    return fruit['spots'] > 0

def grade(fruit):
    return 'large' if weight(fruit) > 200 else 'small'

def weight(fruit):
    return fruit['grams']

def variety(fruit):
    return fruit['cultivar']

def sort_fruit(fruit):
    if blemishes(fruit):
        return None
    return variety(fruit), grade(fruit)
""",
        "packing": """def sort_fruit(fruit):
    return crate(fruit['cultivar'], fruit)

def crate(label, fruit):
    return {label: [fruit]}
""",
    }),
    "Z19": ("parcel", "Trace calls from `dispatch` to `deliver`.", {
        "dispatch": """from .depots import route

def dispatch(item):
    return route(item, item['zone'])
""",
        "depots": """from .courier import deliver

def route(item, zone):
    return relay(item, zone[0])

def relay(item, district):
    return deliver(item, district)
""",
        "courier": """def deliver(item, district):
    return district, item['address']

def dispatch(item):
    return deliver(item, 'local')
""",
    }),
    "Z20": ("mosaic", "Trace calls from `compose` to `tile`.", {
        "layout": """def compose(rows, framed):
    if framed:
        return border(rows)
    return plain(rows)

def border(rows):
    return inset(rows, 2)

def inset(rows, width):
    return [tile(row[width:-width]) for row in rows]

def plain(rows):
    return [tile(row) for row in rows]

def tile(row):
    return {'cells': row}
""",
    }),
    "Z23": ("outliner", "Trace calls from `expand` to `caption`.", {
        "expand": """from .text import title

def expand(node):
    return title(node), children(node)

def children(node):
    return [expand(child) for child in node['items']]
""",
        "text": """def title(node):
    return caption(node['name'])

def caption(name):
    return f'[{name}]'
""",
    }),
    "Z24": ("freight", "Trace calls from `estimate` to `surcharge`.", {
        "estimate": """from .express import rate as rush_rate

def estimate(load, urgent):
    return rush_rate(load) if urgent else rate(load)

def rate(load):
    if load > 50:
        return 20 + rate(load - 50)
    return load * 0.5
""",
        "express": """def rate(load):
    return load + surcharge(load)

def surcharge(load):
    return max(5, load * 0.15)
""",
    }),
    "Z27": ("stargazer", "Trace calls from `observe` to `expose`.", {
        "session": """from .camera import capture

def observe(target):
    return capture(target, target['seconds'])
""",
        "camera": """def capture(target, duration):
    return align(target), shutter(duration)

def align(target):
    return target['angle'] % 360

def shutter(duration):
    return expose(max(1, duration))

def expose(seconds):
    return {'integration': seconds}
""",
    }),
    "Z28": ("pottery", "Trace calls from `fire` to `glaze`.", {
        "kiln": """import pottery.surface as coat

def fire(batch):
    return heat_log(batch), cycle(batch, batch['heat'])

def heat_log(batch):
    return {'start': batch['heat']}

def cycle(batch, heat):
    if heat < 900:
        return cool(batch)
    return coat.finish(batch)

def cool(batch):
    return batch['heat'] - 20
""",
        "surface": """def finish(batch):
    return glaze(batch['clay'], batch['pigment'])

def glaze(clay, pigment):
    return {'body': clay, 'color': pigment}
""",
    }),
    "Z31": ("viaduct", "Trace calls from `inspect` to `approve`.", {
        "span": """def inspect(segment):
    return width(segment), depth(segment)

def width(segment):
    return segment['right'] - segment['left']

def depth(segment):
    return segment['base'] - segment['bed']
""",
        "permit": """from .span import inspect

def review(segment):
    return approve(inspect(segment))

def approve(size):
    return min(size) > 0
""",
    }),
    "Z32": ("programmes", "Edit `schedule` to call `notify` twice.", {
        "events": """def schedule(event):
    return notify(event['name'])

def notify(name):
    return f'Upcoming: {name}'
""",
    }),
}


def sample(key):
    """Return a fresh project and file map for a supported check key."""
    require(type(key) is str and key in _PROJECTS, "invalid_recovery_case")
    project, query, modules = _PROJECTS[key]
    files = {f"src/{project}/{name}.py": body for name, body in modules.items()}
    return {"project": project, "files": files, "query": query}
