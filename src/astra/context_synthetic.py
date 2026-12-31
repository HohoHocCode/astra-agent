"""Original Dev snapshot and line annotations for context selection.

The source strings are inert data. Only files() belongs in a retrieval request.
"""

_PRICE = "src/pricing.py"
_CART = "src/checkout.py"
_BILL = "src/receipts.py"
_BILL_TEST = "tests/test_receipts.py"
_CACHE = "src/page_cache.py"
_PAGE = "src/pages.py"
_PAGE_TEST = "tests/test_pages.py"
_FIELD = "src/fields.py"
_MANIFEST = "src/manifest.py"
_INTAKE = "src/intake.py"
_INTAKE_TEST = "tests/test_intake.py"
_CHANNEL = "src/channels.py"
_DISPATCH = "src/dispatch.py"
_ALERT = "src/alerts.py"
_ALERT_TEST = "tests/test_alerts.py"


def _form_reader(name, fields):
    """Model the expanded Python emitted by a form schema compiler."""
    blocks = ["# Generated validator for optional form fields.\n",
              f"def {name}(data):\n    result = {{}}\n"]
    for field, limit in fields:
        conversion = ".upper()" if field.endswith("_code") else ""
        blocks.append(f'''    if "{field}" in data:
        raw = data["{field}"]
        if not isinstance(raw, str):
            raise TypeError("{field} must be text")
        {field} = raw.strip(){conversion}
        if not {field}:
            raise ValueError("blank {field}")
        if len({field}) > {limit}:
            raise ValueError("{field} exceeds {limit} characters")
        result["{field}"] = {field}
''')
    return "".join(blocks) + "    return result\n"


_BILL_FIELDS = (
    ("company", 120), ("tax_number", 24), ("contact", 80), ("email", 254),
    *((f"{kind}_{field}", size) for kind in ("billing", "shipping") for field, size in (
        ("recipient", 80), ("street", 120), ("suite", 30), ("city", 64),
        ("district", 48), ("province", 48), ("country_code", 2), ("postal_code", 12),
    )),
    ("purchase_order", 32), ("cost_center", 16), ("payment_note", 240),
)
_STOCK_FIELDS = (
    ("supplier", 120), ("supplier_code", 16), ("warehouse", 64), ("zone_code", 8),
    ("aisle", 8), ("rack", 8), ("shelf", 8), ("bin_code", 16),
    ("lot", 24), ("batch", 24), ("source_country", 48), ("supplier_invoice", 40),
    ("receiver", 80), ("shift", 16), ("inspection_note", 200), ("quality_grade", 16),
    ("carrier", 120), ("carrier_code", 10), ("freight_reference", 48), ("seal", 20),
    ("pallet", 24), ("dock", 20), ("handling_note", 240), ("return_reference", 40),
)


def files() -> dict[str, str]:
    """Return a fresh mapping for the four features of a small shop."""
    return {
        _PRICE: """def price_line(unit_cents, count):
    if count < 1:
        raise ValueError("invalid count")
    if unit_cents < 0:
        raise ValueError("negative price")
    return unit_cents * count


def price_lines(rows):
    return sum(price_line(row["price"], row["count"]) for row in rows)


def allowed_credit(subtotal, requested):
    if requested < 0:
        raise ValueError("negative credit")
    return min(subtotal, requested)


def shipping_fee(net_cents):
    return 0 if net_cents >= 5000 else 350
""",
        _CART: """from pricing import allowed_credit, price_lines
from pricing import shipping_fee as freight


def preview_cart(rows):
    active = [row for row in rows if not row.get("void")]
    return price_lines(active)


def settle_cart(rows, credit=0, pickup=False):
    active = []
    units = 0
    for row in rows:
        if row.get("void"):
            continue
        units += row["count"]
        active.append(row)
    if not active:
        raise ValueError("empty cart")
    gross = price_lines(active)
    used = allowed_credit(gross, credit)
    net = gross - used
    delivery = 0 if pickup else freight(gross)
    return {
        "units": units,
        "credit": used,
        "delivery": delivery,
        "balance": net + delivery,
    }
""",
        _BILL: """from checkout import settle_cart as settle


""" + _form_reader("billing_details", _BILL_FIELDS) + """


def issue_receipt(order, customer):
    details = billing_details(order)
    invoice = settle(
        order["lines"],
        # Apply the account credit at settlement, never in the preview.
        credit=customer["credit"],
        pickup=order.get("pickup", False),
    )
    return order["id"], invoice["balance"], details


def unpaid_balance(invoices):
    return sum(item["balance"] for item in invoices if not item.get("paid"))
""",
        _BILL_TEST: """from checkout import settle_cart
from pricing import allowed_credit


def test_credit_ceiling():
    assert allowed_credit(450, 700) == 450


def test_units_on_receipt():
    invoice = settle_cart([
        {"count": 7, "price": 200, "void": True},
        {"count": 3, "price": 100},
    ])
    assert invoice["units"] == 3
""",
        _CACHE: """def cache_key(tenant, page):
    return tenant, page.strip().casefold()


def cache_keys(entries, tenant):
    return [key for key in entries if key[0] == tenant]


def lifetime(plan):
    return 600 if plan == "archive" else 30


class PageCache:
    def __init__(self):
        self.entries = {}

    def put(self, key, value, now, ttl):
        if value is None or ttl <= 0:
            raise ValueError("invalid cache entry")
        self.entries[key] = value, now + ttl

    def get(self, key, now):
        if key not in self.entries:
            return None
        value, expiry = self.entries[key]
        if expiry < now:
            return None
        return value

    def prune(self, now):
        expired = [key for key, (_, expiry) in self.entries.items() if expiry <= now]
        for key in expired:
            del self.entries[key]
        return len(expired)
""",
        _PAGE: """from page_cache import cache_key, lifetime as ttl_for


def load_page(cache, site, page, now, fetch, refresh=False):
    key = cache_key(site["id"], page)
    if not refresh:
        saved = cache.get(key, now)
        if saved is not None:
            return saved
    content = fetch(page)
    cache.put(key, content, now, ttl_for(site["plan"]))
    return content


def after_edit(cache, site, slug, clock, fetch):
    return load_page(
        cache, site, slug, clock(), fetch,
        refresh=True,
    )


def has_preview(cache, tenant, page, now):
    return cache.get(cache_key(tenant, page), now) is not None
""",
        _PAGE_TEST: """from page_cache import PageCache
from pages import has_preview, load_page


def test_empty_body_is_cached():
    cache = PageCache()
    load_page(cache, {"id": 3, "plan": "basic"}, "about", 0, lambda _: "")
    assert has_preview(cache, 3, "about", 1)


def test_fetch_failure():
    def broken(page):
        raise LookupError(page)

    cache = PageCache()
    try:
        load_page(cache, {"id": 4, "plan": "basic"}, "offers", 0, broken)
    except LookupError:
        assert not cache.entries
    else:
        raise AssertionError("missing fetch error")
""",
        _FIELD: """def parse_unit(text):
    return text.strip().lower() or "piece"


def parse_units(text):
    digits = text.strip()
    if not digits.isdecimal():
        raise ValueError("unsigned count required")
    return int(digits)


def item_key(label):
    name = "-".join(label.casefold().split())
    if not name:
        raise ValueError("empty item")
    return name
""",
        _MANIFEST: """from fields import item_key, parse_unit, parse_units as quantity


class ManifestError(ValueError):
    def __init__(self, row, reason):
        super().__init__(reason)
        self.row = row


def read_manifest(lines, delimiter=",", strict=False):
    inventory = {}
    row = 0
    for line in lines:
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        row += 1
        fields = text.split(delimiter)
        if len(fields) != 3:
            raise ManifestError(row, "expected three fields")
        try:
            key = item_key(fields[0])
            count = quantity(fields[1])
            unit = parse_unit(fields[2])
        except ValueError as exc:
            raise ManifestError(row, str(exc)) from exc
        if key in inventory:
            if strict:
                raise ManifestError(row, "duplicate item")
            previous, old_unit = inventory[key]
            if old_unit != unit:
                raise ManifestError(row, "mixed units")
            count += previous
        inventory[key] = count, unit
    return inventory
""",
        _INTAKE: """from manifest import ManifestError, read_manifest


def preview_manifest(lines):
    try:
        return read_manifest(lines)
    except ManifestError as exc:
        return {"warning": str(exc), "line": exc.row}


""" + _form_reader("stock_labels", _STOCK_FIELDS) + """


def import_stock(lines, options):
    labels = stock_labels(options)
    try:
        items = read_manifest(
            lines,
            delimiter=options["separator"],
            # Reject duplicates before committing stock.
            strict=True,
        )
    except ManifestError as exc:
        return {"rejected": exc.row, "reason": str(exc)}
    return {"items": items, "labels": labels}
""",
        _INTAKE_TEST: """from intake import preview_manifest


def test_preview_combines_counts():
    result = preview_manifest(["rice,4,kg", "rice,9,kg"])
    assert result["rice"] == (13, "kg")


def test_preview_mixed_units():
    result = preview_manifest(["rice,4,kg", "rice,9,bag"])
    assert result["warning"] == "mixed units"
""",
        _CHANNEL: """def canonical_sender(value):
    return value.strip().lower()


def canonical_address(value):
    local, sep, domain = value.strip().partition("@")
    if not local or not sep or not domain or "@" in domain:
        raise ValueError("bad recipient")
    return local.casefold() + "@" + domain.casefold()


def attempt_limit(channel):
    return 3 if channel == "email" else 1
""",
        _DISPATCH: """from channels import attempt_limit, canonical_address


class DeliveryFailure(Exception):
    pass


def deliver_alert(channel, targets, text, send, quiet=False, urgent=False):
    if quiet and not urgent:
        return []
    delivered = []
    seen = set()
    for target in targets:
        if target in seen:
            continue
        address = canonical_address(target) if channel == "email" else target
        seen.add(target)
        for attempt in range(attempt_limit(channel)):
            try:
                send(channel, address, text)
            except TimeoutError:
                continue
            except ValueError as exc:
                raise DeliveryFailure("invalid target " + address) from exc
            delivered.append(address)
            break
        else:
            raise DeliveryFailure(address)
    return delivered
""",
        _ALERT: """from dispatch import DeliveryFailure, deliver_alert as notify


def alert_owner(owner, message, send):
    try:
        return notify("email", [owner["email"]], message, send, quiet=owner["quiet"])
    except DeliveryFailure:
        return []


def escalate_alert(team, message, send):
    try:
        return notify(
            "email", team["on_call"], message, send,
            quiet=team["quiet"], urgent=True,
        )
    except DeliveryFailure as exc:
        team["pending"].append((message, str(exc)))
        return []
""",
        _ALERT_TEST: """from alerts import alert_owner, escalate_alert


def test_owner_quiet_hours():
    sent = []
    owner = {"email": "ops@example.org", "quiet": True}
    alert_owner(owner, "restock", lambda *args: sent.append(args))
    assert sent == []


def test_escalation_timeout():
    def timeout(*args):
        raise TimeoutError

    team = {"on_call": ["lead@example.org"], "quiet": True, "pending": []}
    escalate_alert(team, "stockout", timeout)
    assert team["pending"] == [("stockout", "lead@example.org")]
""",
    }


def tasks() -> tuple:
    """Dev questions, mandatory line fragments and relevant inclusive line ranges.

    Positions are registered independently of the source generator. All line
    numbers start at one. Ranges describe useful context for each question.
    """
    return (
        ("SD01", "definition",
         "Hàm nào kiểm tra mã bưu chính thanh toán và từ chối mã trống hoặc quá dài?",
         ((_BILL, 5, "def billing_details("), (_BILL, 122, "if not billing_postal_code:"),
          (_BILL, 124, "if len(billing_postal_code) > 12:")),
         ((_BILL, 5, 6), (_BILL, 117, 126))),
        ("SD02", "definition",
         "Where is a cache key for one page defined and how is the tenant kept distinct?",
         ((_CACHE, 1, "def cache_key("), (_CACHE, 2, "return tenant, page.strip().casefold()")),
         ((_CACHE, 1, 2),)),
        ("SD03", "definition",
         "Where does parse_units reject a leading plus sign and convert valid digits to a number?",
         ((_FIELD, 7, "if not digits.isdecimal():"), (_FIELD, 8, "unsigned count required"),
          (_FIELD, 9, "return int(digits)")),
         ((_FIELD, 5, 9),)),
        ("SD04", "definition",
         "Which recipient validator rejects an email address with no local part?",
         ((_CHANNEL, 5, "def canonical_address("), (_CHANNEL, 7, "if not local or not sep"),
          (_CHANNEL, 8, 'raise ValueError("bad recipient")')),
         ((_CHANNEL, 5, 9),)),

        ("SD05", "caller",
         "Which receipt routine calls settle_cart through an alias and supplies customer credit?",
         ((_BILL, 1, "import settle_cart as settle"), (_BILL, 241, "def issue_receipt("),
          (_BILL, 243, "invoice = settle("), (_BILL, 246, 'credit=customer["credit"]')),
         ((_BILL, 1, 1), (_BILL, 241, 249))),
        ("SD06", "caller",
         "Sau khi sửa trang, chỗ nào gọi load_page với tùy chọn buộc tải lại?",
         ((_PAGE, 15, "def after_edit("), (_PAGE, 16, "return load_page("),
          (_PAGE, 18, "refresh=True")),
         ((_PAGE, 6, 10), (_PAGE, 15, 19))),
        ("SD07", "caller",
         "Which caller passes a custom separator to read_manifest and enables strict mode?",
         ((_INTAKE, 258, "def import_stock("), (_INTAKE, 261, "items = read_manifest("),
          (_INTAKE, 263, 'delimiter=options["separator"]'), (_INTAKE, 265, "strict=True")),
         ((_INTAKE, 258, 266),)),
        ("SD08", "caller",
         "Luồng nào gọi deliver_alert để gửi email khẩn cho đội trực ngay cả trong giờ yên lặng?",
         ((_ALERT, 1, "deliver_alert as notify"), (_ALERT, 11, "def escalate_alert("),
          (_ALERT, 14, '"email", team["on_call"]'), (_ALERT, 15, "urgent=True")),
         ((_ALERT, 1, 1), (_ALERT, 11, 16), (_DISPATCH, 8, 10))),

        ("SD09", "dependency",
         "How does settle_cart cap the requested credit before computing the net amount?",
         ((_CART, 21, "used = allowed_credit(gross, credit)"), (_CART, 22, "net = gross - used"),
          (_PRICE, 16, "return min(subtotal, requested)")),
         ((_CART, 1, 1), (_CART, 20, 22), (_PRICE, 13, 16))),
        ("SD10", "dependency",
         "Trace how the archive plan determines the expiry time stored by load_page.",
         ((_CACHE, 10, 'return 600 if plan == "archive"'), (_CACHE, 20, "value, now + ttl"),
          (_PAGE, 1, "lifetime as ttl_for"), (_PAGE, 11, 'ttl_for(site["plan"])')),
         ((_CACHE, 9, 10), (_CACHE, 17, 20), (_PAGE, 1, 1), (_PAGE, 10, 12))),
        ("SD11", "dependency",
         "Khi nhập kho, import_stock dùng hàm nào để chuẩn hóa carrier_code và giới hạn độ dài?",
         ((_INTAKE, 188, "carrier_code = raw.strip().upper()"),
          (_INTAKE, 191, "if len(carrier_code) > 10:"), (_INTAKE, 259, "labels = stock_labels(")),
         ((_INTAKE, 12, 13), (_INTAKE, 184, 193), (_INTAKE, 258, 259), (_INTAKE, 269, 269))),
        ("SD12", "dependency",
         "What controls how many times deliver_alert can try an email after timeouts?",
         ((_CHANNEL, 13, 'return 3 if channel == "email"'),
          (_DISPATCH, 18, "range(attempt_limit(channel))"),
          (_DISPATCH, 21, "except TimeoutError:")),
         ((_CHANNEL, 12, 13), (_DISPATCH, 1, 1), (_DISPATCH, 18, 22), (_DISPATCH, 25, 28))),

        ("SD13", "bug",
         "Tiền hàng sau khi trừ credit đã dưới ngưỡng, vì sao đơn vẫn được miễn phí giao hàng?",
         ((_CART, 2, "shipping_fee as freight"), (_CART, 22, "net = gross - used"),
          (_CART, 23, "else freight(gross)"),
          (_PRICE, 20, "return 0 if net_cents >= 5000")),
         ((_CART, 2, 2), (_CART, 20, 23), (_CART, 27, 28), (_PRICE, 19, 20))),
        ("SD14", "bug",
         "Why can PageCache.get return an entry that prune would remove at the exact expiry time?",
         ((_CACHE, 26, "if expiry < now:"), (_CACHE, 28, "return value"),
          (_CACHE, 31, "if expiry <= now]"), (_CACHE, 33, "del self.entries[key]")),
         ((_CACHE, 22, 28), (_CACHE, 30, 34))),
        ("SD15", "bug",
         "Vì sao read_manifest báo sai vị trí bản ghi thiếu cột sau dòng trống hoặc chú thích?",
         ((_MANIFEST, 15, 'if not text or text.startswith("#")'), (_MANIFEST, 16, "continue"),
          (_MANIFEST, 17, "row += 1"), (_MANIFEST, 20, 'row, "expected three fields"')),
         ((_MANIFEST, 4, 7), (_MANIFEST, 12, 20))),
        ("SD16", "bug",
         "Why might one email alert be sent twice to addresses differing only in case?",
         ((_CHANNEL, 9, 'local.casefold() + "@" + domain.casefold()'),
          (_DISPATCH, 14, "if target in seen:"), (_DISPATCH, 16, "canonical_address(target)"),
          (_DISPATCH, 17, "seen.add(target)")),
         ((_CHANNEL, 5, 9), (_DISPATCH, 12, 20))),

        ("SD17", "impact",
         "Which receipt and unpaid total reads must change if settle_cart renames balance?",
         ((_BILL, 249, 'invoice["balance"]'), (_BILL, 253, 'sum(item["balance"]')),
         ((_BILL, 241, 249), (_BILL, 252, 253), (_CART, 24, 29))),
        ("SD18", "impact",
         "Which page load and preview checks break if PageCache.get raises on a miss?",
         ((_PAGE, 7, "saved = cache.get("), (_PAGE, 8, "if saved is not None:"),
          (_PAGE, 23, "get(cache_key(tenant, page), now) is not None")),
         ((_CACHE, 22, 28), (_PAGE, 4, 10), (_PAGE, 22, 23))),
        ("SD19", "impact",
         "Bỏ ManifestError.row thì phải sửa chỗ nào khi báo lỗi xem trước và nhập kho?",
         ((_INTAKE, 8, '"line": exc.row'), (_INTAKE, 268, '"rejected": exc.row')),
         ((_INTAKE, 4, 8), (_INTAKE, 258, 258), (_INTAKE, 267, 268), (_MANIFEST, 4, 7))),
        ("SD20", "impact",
         "Which handlers break if exhausted retries raise TimeoutError instead of DeliveryFailure?",
         ((_ALERT, 7, "except DeliveryFailure:"), (_ALERT, 17, "except DeliveryFailure as exc:"),
          (_DISPATCH, 28, "raise DeliveryFailure(address)")),
         ((_ALERT, 4, 8), (_ALERT, 11, 19), (_DISPATCH, 18, 22), (_DISPATCH, 25, 28))),

        ("SD21", "test",
         "Kiểm thử nào chứng minh một mặt hàng bị hủy không làm tăng số lượng trên hóa đơn?",
         ((_BILL_TEST, 9, "def test_units_on_receipt("),
          (_BILL_TEST, 11, '"count": 7, "price": 200, "void": True'),
          (_BILL_TEST, 12, '"count": 3, "price": 100'), (_BILL_TEST, 14, 'invoice["units"] == 3')),
         ((_BILL_TEST, 9, 14),)),
        ("SD22", "test",
         "Which test expects a page fetch to propagate LookupError and leave the cache empty?",
         ((_PAGE_TEST, 11, "def test_fetch_failure("), (_PAGE_TEST, 17, '"offers", 0, broken)'),
          (_PAGE_TEST, 18, "except LookupError:"), (_PAGE_TEST, 19, "assert not cache.entries")),
         ((_PAGE_TEST, 11, 21),)),
        ("SD23", "test",
         "Which preview test expects a warning when the same item appears with conflicting units?",
         ((_INTAKE_TEST, 9, "def test_preview_mixed_units("),
          (_INTAKE_TEST, 10, '"rice,4,kg", "rice,9,bag"'),
          (_INTAKE_TEST, 11, 'assert result["warning"] == "mixed units"')),
         ((_INTAKE_TEST, 9, 11),)),
        ("SD24", "test",
         "Kiểm thử nào xác nhận alert_owner không gọi hàm gửi khi chủ cửa hàng bật giờ yên lặng?",
         ((_ALERT_TEST, 4, "def test_owner_quiet_hours("),
          (_ALERT_TEST, 6, '"ops@example.org", "quiet": True'),
          (_ALERT_TEST, 7, "lambda *args: sent.append(args)"),
          (_ALERT_TEST, 8, "assert sent == []")),
         ((_ALERT_TEST, 4, 8),)),
    )
