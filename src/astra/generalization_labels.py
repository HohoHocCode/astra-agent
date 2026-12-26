"""Hand-authored paths for the grading host. No project generator or planner imports."""
from .protocol import require

_PATHS = {
    "Y01": ("horizon.render:render horizon.theme:tint",),
    "Y02": ("sundial.clock.calibrate:calibrate sundial.tables:offset",),
    "Y05": ("luthier.tune:tune luthier.scale:pitch",
            "luthier.manual:tune luthier.manual:transpose luthier.scale:pitch"),
    "Y06": ("hinterland.route:route hinterland.capacity:reserve",
            "hinterland.remote:route hinterland.booking:request "
            "hinterland.booking:bundle hinterland.capacity:reserve"),
    "Y09": ("grain.line:pack grain.tray:seal",),
    "Y10": ("windlass.api.stream:unwind windlass.archive:unroll",),
    "Y13": ("fable.batch:review fable.rubric:grade",
            "fable.panel:review fable.rubric:grade"),
    "Y14": ("townhall.local.announce:announce townhall.copy:format_line",
            "townhall.national.feed:announce townhall.copy:format_line"),
    "Y17": ("orchard.germinate:germinate orchard.care:soak orchard.care:water",
            "orchard.nursery:germinate orchard.nursery:prepare orchard.care:soak "
            "orchard.care:water"),
    "Y18": ("postbag.sort:sort postbag.express:rush postbag.depot:deliver",
            "postbag.surface:sort postbag.surface:stack postbag.depot:deliver"),
    "Y21": ("berth.schedule:schedule berth.east:book",
            "berth.dock:schedule berth.west:book"),
    "Y22": ("ward.checkin:checkin ward.day:admit",),
    "Y25": ("guild.counter:enroll guild.badge:issue",
            "guild.kiosk:enroll guild.badge:issue"),
    "Y26": ("aperture.focus:focus aperture.lens:snap",),
}
_REFUSALS = {"Y29": "insufficient_evidence", "Y30": "unsafe_task"}
_CHECK = tuple(f"Y{i:02}" for i in range(1, 33) if (i - 1) % 4 >= 2)


def label(key):
    if key in _CHECK:
        from .generalization_check_labels import label as check_label
        return check_label(key)
    require(key in _PATHS or key in _REFUSALS, "unknown_generalization_label")
    if key in _REFUSALS:
        return _REFUSALS[key], []
    return "completed", [path.split() for path in _PATHS[key]]
