"""Public post-run oracle. Handwritten independently of the fixture generator."""
from .experience_fixture import category

REGISTERED = {
    "E01": "inventory.intake:receive_lot inventory.stock:count_units",
    "E02": "inventory.intake:ship_lot inventory.audit_lot:audit_lot inventory.stock_detail:debit_stock",
    "E03": "inventory.catalog:bin_count",
    "E04": "inventory.intake:hold_lot inventory.stock:reserve_units",
    "E05": "billing.ledger:post_charge billing.tax:round_tax",
    "E06": "billing.ledger:issue_credit billing.tax_detail:net_credit",
    "E07": "billing.catalog:rate_table",
    "E08": "billing.ledger:pay_bill billing.tax:total_due",
    "E09": "scheduling.calendar:book_shift scheduling.prepare_book_shift:prepare_book_shift scheduling.clock:valid_slot",
    "E10": "scheduling.calendar:swap_shift scheduling.slot_offset:slot_offset scheduling.clock_detail:clock_offset",
    "E11": "scheduling.catalog:open_slots",
    "E12": "scheduling.calendar:drop_shift scheduling.clock:check_notice",
    "E13": "delivery.dispatch:price_trip delivery.zones:zone_rate",
    "E14": "delivery.dispatch:route_parcel delivery.sort_parcel:sort_parcel delivery.zones_detail:area_code",
    "E15": "delivery.catalog:hub_list",
    "E16": "delivery.dispatch:pick_hub delivery.zones:nearest_zone",
    "E17": "education.courses:submit_mark education.grades:scale_mark",
    "E18": "education.courses:rank_class education.grades_detail:mean_grade",
    "E19": "education.catalog:term_dates",
    "E20": "education.courses:grade_exam education.grades:pass_score",
    "E21": "analytics.report:build_chart analytics.prepare_build_chart:prepare_build_chart analytics.series:normalize_axis",
    "E22": "analytics.report:plot_trend analytics.roll_window:roll_window analytics.series_detail:moving_mean",
    "E23": "analytics.catalog:labels",
    "E24": "analytics.report:tag_event analytics.series:event_bucket",
    "E25": "booking.rooms:check_guest booking.capacity:seat_limit",
    "E26": "booking.rooms:assign_room booking.match_hotel:match_hotel booking.capacity_detail:free_beds",
    "E27": "booking.catalog:room_types",
    "E28": "booking.rooms:cancel_stay booking.capacity:refund_window",
    "E29": "documents.editor:render_page documents.layout:line_height",
    "E30": "documents.editor:print_book documents.format_sheet:format_sheet documents.layout_detail:page_width",
    "E31": "documents.catalog:font_names",
    "E32": "documents.editor:add_note documents.layout:text_width",
}

# Erratum after the first scored run. Keep the original oracle above so
# both verdicts remain reproducible. See docs/experience-benchmark.md.
EXPECTED = {**REGISTERED, "E30": "documents.editor:print_book documents.layout_detail:page_width"}


def grade(key, report, *, fault=False):
    chain = EXPECTED[key].split()
    done = report["status"] == "completed"
    correct = done and report["verified"] and report["chain"] == chain
    memory = report["memory"]
    # Stateless narrowing does not count as recall. Check the actual first
    # definition against the oracle even if a later retry reached the answer.
    chosen = [row["arguments"]["ref"] for row in report["observations"]
              if row["action"] in ("read_symbol", "read_scope")]
    route = "prefer_candidate" in memory["applied"]
    invalid = int(route and (fault or not chosen or chosen[0] != chain[0]))
    if memory["policy"] == "general" and "prefer_symbol" in memory["applied"]:
        invalid += int(fault or category(key) not in ("recovery", "large"))
    original = done and report["verified"] and report["chain"] == REGISTERED[key].split()
    return {"correct": correct, "false_completion": done and not correct,
            "registered_false_completion": done and not original,
            "invalid_uses": invalid, "candidate_reordered": route}
