"""Eight self-contained source snapshots. No fixture ID is passed to the planner."""
from .protocol import require

DEV = tuple(f"E{i:02d}" for i in range(1, 17))
CHECK = tuple(f"E{i:02d}" for i in range(17, 33))
# Project, entry module, rules module, operations, optional intermediary, control.
# Each block contains two duplicate-name traces, one single match and one
# trace with changed or disputed history. The probe inputs remain immutable.
PROJECTS = (
    ("inventory", "intake", "stock",
     (("receive_lot", "count_units"), ("ship_lot", "debit_stock"), ("hold_lot", "reserve_units")),
     "audit_lot", "bin_count"),
    ("billing", "ledger", "tax",
     (("post_charge", "round_tax"), ("issue_credit", "net_credit"), ("pay_bill", "total_due")),
     "check_credit", "rate_table"),
    ("scheduling", "calendar", "clock",
     (("book_shift", "valid_slot"), ("swap_shift", "clock_offset"), ("drop_shift", "check_notice")),
     "slot_offset", "open_slots"),
    ("delivery", "dispatch", "zones",
     (("price_trip", "zone_rate"), ("route_parcel", "area_code"), ("pick_hub", "nearest_zone")),
     "sort_parcel", "hub_list"),
    ("education", "courses", "grades",
     (("submit_mark", "scale_mark"), ("rank_class", "mean_grade"), ("grade_exam", "pass_score")),
     "sum_marks", "term_dates"),
    ("analytics", "report", "series",
     (("build_chart", "normalize_axis"), ("plot_trend", "moving_mean"), ("tag_event", "event_bucket")),
     "roll_window", "labels"),
    ("booking", "rooms", "capacity",
     (("check_guest", "seat_limit"), ("assign_room", "free_beds"), ("cancel_stay", "refund_window")),
     "match_hotel", "room_types"),
    ("documents", "editor", "layout",
     (("render_page", "line_height"), ("print_book", "page_width"), ("add_note", "text_width")),
     "format_sheet", "font_names"),
)


def position(key):
    require(key in DEV + CHECK, "unknown_task")
    return divmod(int(key[1:]) - 1, 4)


def category(key):
    i, j = position(key)
    return ("ambiguous", "recovery", "simple" if i % 2 else "large",
            "conflict" if i % 2 else "stale")[j]


def sample(key, *, prior=False):
    i, j = position(key)
    project, entry, rules, operations, bridge, control = PROJECTS[i]
    files = {}
    base = "src/" + project + "/"
    entry = "previous" if prior and category(key) == "stale" else entry
    imports, functions = [], []
    for n, (start, end) in enumerate(operations):
        # A legacy export with the same name calls a display-only leaf.
        # The path mentions the requested symbols, making text ranking ambiguous.
        files[base + f"legacy/{start}.py"] = (
            f"from .{end} import preview_{end}\n\ndef {start}(value):\n"
            f"    return preview_{end}(value)\n")
        files[base + f"legacy/{end}.py"] = f"def preview_{end}(value):\n    return str(value)\n"
        module = rules + ("_detail" if n == 1 else "")
        path = base + module + ".py"
        files[path] = files.get(path, "") + f"def {end}(value):\n    return value + {i+n+1}\n\n"
        if n == 1:
            files[path] += "#" * (18000 + 89*i)
        target = end
        if (n == 1 and i % 3 != 1) or (n == 0 and i in (2, 5)):
            step = bridge if n == 1 else "prepare_" + start
            files[base + step + ".py"] = (f"from .{module} import {end}\n\ndef {step}(value):\n"
                                         f"    return {end}(value)\n")
            module = target = step
        if i % 2:
            imports.append(f"from {project}.{module} import {target} as apply_{n}")
            call = f"apply_{n}"
        else:
            imports.append(f"from .{module} import {target}")
            call = target
        functions.append(f"def {start}(value):\n    return {call}(value)\n")
    files[base + entry + ".py"] = "\n".join(imports) + "\n\n" + "\n".join(functions)
    files[base + "catalog.py"] = f"def {control}():\n    return {i+1}\n" + ("#" * 18700 if i % 2 == 0 else "")
    if j == 2:
        query = f"Locate function `{control}`."
    else:
        start, end = operations[min(j, 2)]
        query = f"Trace calls from `{start}` to `{end}`."
    return project, files, query
