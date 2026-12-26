"""Grader-only path and symbol expectations. Never import from search or agent code."""

# Each row names mandatory evidence. A method needs its body, not the class header.
EXPECTED = {
    "R01": "shop.validation:positive_quantity",
    "R02": "shop.stock:Inventory.reserve",
    "R03": "shop.invoice:invoice_total shop.pricing:line_price shop.validation:positive_quantity",
    "R04": "parcel.dispatch:dispatch parcel.pricing:line_price parcel.weights:billable_weight",
    "R05": "shop.orders:order_invoice shop.invoice:cart_invoice shop.cart:subtotal shop.pricing:line_price",
    "R06": "shop.pricing:line_price shop.cart:subtotal shop.invoice:invoice_total",
    "R07": "parcel.weights:billable_weight parcel.pricing:line_price parcel.dispatch:dispatch",
    "R08": "tests.test_validation:test_negative_quantity shop.validation:positive_quantity",
    "R09": "tests.test_returns:test_partial_refund shop.returns:issue_refund",
    "R10": "shop.pricing:line_price",
    "R11": "parcel.pricing:line_price tests.test_shipping:test_shipping",
    "R12": "",
    "R13": "shop.cart:subtotal",
    "R14": "shop.returns:issue_refund shop.pricing:line_price shop.validation:positive_quantity",
    "R15": "shop.orders:order_invoice shop.invoice:cart_invoice shop.cart:subtotal",
    "R16": "tests.test_stock:test_insufficient_inventory shop.stock:Inventory.reserve",
    "R17": "parcel.pricing:line_price",
    "R18": "",
}
