# Following dependencies without running the source

The index parses one Python source at a time with `ast.parse`. An entry
records the full module name, definition kind and inclusive source lines.
Decorators and class methods are retained. Module keys include the package
name so `shop.pricing` and `parcel.pricing` remain distinct.

```mermaid
flowchart LR
    Orders[shop.orders] --> Invoice[shop.invoice]
    Invoice --> Cart[shop.cart]
    Invoice --> Price[shop.pricing]
    Cart --> Price
    Returns[shop.returns] --> Price
    Price --> Check[shop.validation]
    Dispatch[parcel.dispatch] --> Freight[parcel.pricing]
    Freight --> Weight[parcel.weights]
    Test[tests.test_shipping] --> Freight
```

The arrow points from importer to dependency. The reverse index finds the
modules affected by a change. From `shop.pricing`, one hop reaches cart,
invoice and returns. Two hops also reach orders and associated tests.
Impact follows imports conservatively, even if the caller uses another
definition. The default traversal is two hops and the maximum is eight.
A visited set bounds traversal. A separate reachability check identifies
modules with a nonempty path back to themselves.

Call edges include the target module, symbol and caller line. The resolver
recognizes module-level imports, aliases, package-relative forms and simple
names. It flags unsupported or ambiguous cases such as dynamic dispatch,
star imports, unresolved targets and shadowed aliases as `unknown`.
A module can have both known edges and unresolved calls. The analysis cannot
prove the absence of other callers. It does not implement the Python runtime,
general scope analysis, inherited method resolution or dynamic import hooks.

See the [index](../src/astra/repository_index.py) and [graph](../src/astra/dependency_graph.py).
