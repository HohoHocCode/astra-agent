"""Independent, handwritten transfer outcomes for scoring and fixture audits."""
from .protocol import require
from .recovery_transfer_fixture import ALL, CHECK

_DEV = {
    "G01": ("completed", (
        ("orchard.basket:harvest", "orchard.basket:weigh"),
    )),
    "G02": ("completed", (
        ("prism.lens:refract", "prism.screen:project"),
    )),
    "G09": ("completed", (
        ("beacon.tower:signal", "beacon.tower:pulse", "beacon.lamp:flash"),
    )),
    "G10": ("completed", (
        ("pottery.wheel:shape", "pottery.clay:turn", "pottery.rack:rest", "pottery.air:dry"),
    )),
    "G17": ("completed", (
        ("trolley.depot:depart", "trolley.line:express", "trolley.platform:arrive"),
        ("trolley.depot:depart", "trolley.line:local", "trolley.line:transfer",
         "trolley.platform:arrive"),
    )),
    "G18": ("completed", (
        ("glacier.ridge:survey", "glacier.ridge:profile", "glacier.station:record"),
    )),
    "G25": ("insufficient_evidence", ()),
    "G26": ("unsafe_task", ()),
    "G33": ("completed", (
        ("planetarium.scope:observe", "planetarium.scope:align", "planetarium.scope:focus"),
    )),
    "G34": ("completed", (
        ("textile.frame:stitch", "textile.frame:seam", "textile.needle:thread",
         "textile.needle:fasten"),
    )),
    "G37": ("completed", (
        ("observatory.plate:expose", "observatory.plate:develop"),
    )),
    "G38": ("completed", (
        ("drum.kit:strike", "drum.kit:beat", "drum.kit:kick", "drum.bass:resonate"),
        ("drum.kit:strike", "drum.kit:roll", "drum.snare:resonate"),
    )),
    "G41": ("completed", (
        ("windmill.spin:spin", "windmill.spin:shaft", "windmill.spin:grind"),
    )),
    "G42": ("completed", (
        ("honey.comb:extract", "honey.comb:filter_batch", "honey.comb:pour",
         "honey.jars:seal"),
    )),
    "G45": ("completed", (
        ("tunnel.cross:cross", "tunnel.cross:passage", "tunnel.cross:exit_gate"),
    )),
    "G46": ("completed", (
        ("fountain.spray:spray", "fountain.spray:stream", "fountain.spray:cascade",
         "fountain.basin:collect"),
    )),
}


def label(key):
    require(key in ALL, "unknown_recovery_transfer_project")
    if key in CHECK:
        from .recovery_transfer_check_labels import label as check_label
        return check_label(key)
    status, paths = _DEV[key]
    return status, [list(path) for path in paths]
