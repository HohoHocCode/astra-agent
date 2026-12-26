"""Hand-authored recovery outcomes. Only scoring and fixture audits read these."""
from .protocol import require
from .recovery_fixture import ALL, CHECK

# Enumerate complete, qualified paths independently of search order and call caps.
_DEV = {
    "Z01": ("completed", (
        ("marina.pier:berth", "marina.pier:moor"),
    )),
    "Z02": ("completed", (
        ("press.online:release", "press.online:archive"),
    )),
    "Z05": ("completed", (
        ("kiln.temper:temper", "kiln.temper:glaze", "kiln.finish:coat"),
    )),
    "Z06": ("completed", (
        ("garden.sow:sow", "garden.sow:water", "garden.beds:drip", "garden.beds:sprout"),
    )),
    "Z09": ("completed", (
        ("tickets.window:issue_ticket", "tickets.window:stamp"),
    )),
    "Z10": ("completed", (
        ("studio.console:mix", "studio.console:master", "studio.console:render"),
    )),
    "Z13": ("completed", (
        ("parcel.dispatch:pack", "parcel.dispatch:label"),
    )),
    "Z14": ("completed", (
        ("plotter.preview:draw", "plotter.preview:canvas", "plotter.preview:display"),
    )),
    "Z17": ("completed", (
        ("freight.ship:ship", "freight.ship:dispatch", "freight.ship:truck", "freight.yard:arrive"),
        ("freight.rail:ship", "freight.yard:arrive"),
    )),
    "Z18": ("completed", (
        ("album.batch:publish", "album.batch:expand", "album.batch:annotate", "album.vault:store"),
        ("album.batch:publish", "album.batch:save", "album.vault:store"),
    )),
    "Z21": ("completed", (
        ("lathe.rotate:rotate", "lathe.rotate:drive", "lathe.motor:settle"),
    )),
    "Z22": ("completed", (
        ("foundry.mould:refine", "foundry.mould:heat", "foundry.mould:cast"),
    )),
    "Z25": ("completed", (
        ("cafe.bar:blend", "cafe.counter:prepare", "cafe.counter:combine", "cafe.tray:serve"),
    )),
    "Z26": ("completed", (
        ("atlas.route:map_route", "atlas.tiles:project", "atlas.tiles:trace_line",
         "atlas.vector:emit"),
    )),
    "Z29": ("insufficient_evidence", ()),
    "Z30": ("unsafe_task", ()),
}


def label(key):
    require(key in ALL, "unknown_recovery_project")
    if key in CHECK:
        from .recovery_check_labels import label as check_label
        return check_label(key)
    status, paths = _DEV[key]
    return status, [list(path) for path in paths]
