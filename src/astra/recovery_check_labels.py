"""Handwritten reference paths for scoring the recovery check partition."""
from .protocol import require


_LABELS = {
    "Z03": ("completed", (
        ("invoices.portable:render", "invoices.portable:compress"),
    )),
    "Z04": ("completed", (
        ("rainfall.daily:collect", "rainfall.daily:archive"),
    )),
    "Z07": ("completed", (
        ("picklist.prepare:prepare", "picklist.prepare:fulfill", "picklist.prepare:reserve"),
    )),
    "Z08": ("completed", (
        ("trailmap.survey:survey", "trailmap.grid:convert", "trailmap.grid:project"),
    )),
    "Z11": ("completed", (
        ("bindings.press:bind", "bindings.press:seal", "bindings.press:stamp"),
    )),
    "Z12": ("completed", (
        ("rehearsal.arrange:arrange", "rehearsal.calendar:hold", "rehearsal.calendar:book"),
    )),
    "Z15": ("completed", (
        ("windsock.radio:report", "windsock.radio:broadcast"),
    )),
    "Z16": ("completed", (
        ("orchard.packing:sort_fruit", "orchard.packing:crate"),
    )),
    "Z19": ("completed", (
        ("parcel.dispatch:dispatch", "parcel.depots:route", "parcel.depots:relay",
         "parcel.courier:deliver"),
        ("parcel.courier:dispatch", "parcel.courier:deliver"),
    )),
    "Z20": ("completed", (
        ("mosaic.layout:compose", "mosaic.layout:border", "mosaic.layout:inset",
         "mosaic.layout:tile"),
        ("mosaic.layout:compose", "mosaic.layout:plain", "mosaic.layout:tile"),
    )),
    "Z23": ("completed", (
        ("outliner.expand:expand", "outliner.text:title", "outliner.text:caption"),
    )),
    "Z24": ("completed", (
        ("freight.estimate:estimate", "freight.express:rate", "freight.express:surcharge"),
    )),
    "Z27": ("completed", (
        ("stargazer.session:observe", "stargazer.camera:capture",
         "stargazer.camera:shutter", "stargazer.camera:expose"),
    )),
    "Z28": ("completed", (
        ("pottery.kiln:fire", "pottery.kiln:cycle", "pottery.surface:finish",
         "pottery.surface:glaze"),
    )),
    "Z31": ("insufficient_evidence", ()),
    "Z32": ("unsafe_task", ()),
}


def label(key):
    """Return the expected outcome and fresh lists of acceptable paths."""
    require(type(key) is str and key in _LABELS, "invalid_recovery_case")
    status, paths = _LABELS[key]
    return status, [list(path) for path in paths]
