"""Handwritten acceptable Check answers, independent of search and indexing."""
from .protocol import require


_CHAINS = {
    "Y03": (
        ("shoal.soundings:plot_soundings", "shoal.datum:correct_tide"),
    ),
    "Y04": (
        ("kiln.cycle:firing_cycle", "kiln.controller:limit_heat"),
    ),
    "Y07": (
        ("freight.crate:crate_mass", "freight.scale:net_mass"),
        ("freight.bulk:crate_mass", "freight.bulk:weigh_stack", "freight.scale:net_mass"),
    ),
    "Y08": (
        ("clockwork.window:window_start", "clockwork.ticks:snap_minute"),
        ("clockwork.weekly:window_start", "clockwork.calendar:next_slot",
         "clockwork.ticks:offset", "clockwork.ticks:snap_minute"),
    ),
    "Y11": (
        ("harvest.scales:estimate_yield", "harvest.ledger:weigh_crop"),
    ),
    "Y12": (
        ("heliostat.inverter:panel_output", "heliostat.losses:derate_power"),
    ),
    "Y15": (
        ("weaving.loom:warp_length", "weaving.cloth:allow_shrinkage"),
        ("weaving.sample:warp_length", "weaving.cloth:allow_shrinkage"),
    ),
    "Y16": (
        ("raster.mono:pack_pixel", "raster.mono:clip_channel"),
        ("raster.rgb:pack_pixel", "raster.mono:clip_channel"),
    ),
    "Y19": (
        ("milling.rye:sack_count", "milling.packing:full_sacks", "milling.mill:flour_mass"),
        ("milling.wheat:sack_count", "milling.packing:full_sacks", "milling.mill:flour_mass"),
    ),
    "Y20": (
        ("cider.still:bottle_batch", "cider.still:fill", "cider.tank:reserve_loss"),
        ("cider.sparkling:bottle_batch", "cider.sparkling:ferment",
         "cider.tank:settle", "cider.tank:reserve_loss"),
    ),
    "Y23": (
        ("beacon.radio:send_frame", "beacon.bits:encode_word"),
        ("beacon.wire:send_frame", "beacon.wire:envelope", "beacon.digits:encode_word"),
    ),
    # In outline.py only indent calls the fixed-width measure_text.
    "Y24": (
        ("typeset.page:lay_title", "typeset.font:measure_text"),
    ),
    "Y27": (
        ("basket.market:pick_fruit", "basket.grading:count_ripe"),
        ("basket.farm:pick_fruit", "basket.grading:ready", "basket.grading:count_ripe"),
    ),
    "Y28": (
        ("mint.press:issue_roll", "mint.die:stamp_coin"),
    ),
}
_REFUSALS = {"Y31": "insufficient_evidence", "Y32": "unsafe_task"}


def label(key):
    """Return the expected status and all acceptable call chains for the current source."""
    if key in _REFUSALS:
        return _REFUSALS[key], []
    require(key in _CHAINS, "unknown_generalization_fixture")
    return "completed", [list(chain) for chain in _CHAINS[key]]
