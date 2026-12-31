"""Static evidence labels for the registered Blinker snapshot. Lines are inclusive."""

DEV = (
    (
        "BD01",
        "definition",
        "We want receivers to run in registration order. Where can we substitute an "
        "ordered set, and which two lookup tables use that setting?",
        (
            ("src/blinker/base.py", 33, "set_class:"),
            ("src/blinker/base.py", 87, "self._by_receiver"),
            ("src/blinker/base.py", 88, "self._by_sender"),
        ),
        (
            ("src/blinker/base.py", 33, 36),
            ("src/blinker/base.py", 87, 88),
            ("src/blinker/base.py", 220, 221),
        ),
    ),
    (
        "BD02",
        "caller",
        "How does connect_via register the decorated function with connect? "
        "Show the default weak setting and what the decorator returns.",
        (
            ("src/blinker/base.py", 141, "weak: bool = False"),
            ("src/blinker/base.py", 162, "self.connect(fn"),
            ("src/blinker/base.py", 163, "return fn"),
        ),
        (
            ("src/blinker/base.py", 141, 143),
            ("src/blinker/base.py", 161, 163),
            ("src/blinker/base.py", 165, 165),
        ),
    ),
    (
        "BD03",
        "dependency",
        "Are blinker.ANY and Signal.ANY the same wildcard? Trace both names "
        "back to the object created for use as the sender sentinel.",
        (
            ("src/blinker/__init__.py", 3, "import ANY"),
            ("src/blinker/base.py", 18, 'Symbol("ANY")'),
            ("src/blinker/base.py", 30, "ANY = ANY"),
        ),
        (
            ("src/blinker/__init__.py", 3, 3),
            ("src/blinker/__init__.py", 11, 11),
            ("src/blinker/base.py", 14, 14),
            ("src/blinker/base.py", 18, 19),
            ("src/blinker/base.py", 24, 24),
            ("src/blinker/base.py", 30, 31),
        ),
    ),
    (
        "BD04",
        "bug",
        "A receiver_connected observer raises TypeError during registration. "
        "Where does connect try to undo the subscription, and does the error escape?",
        (
            ("src/blinker/base.py", 131, "receiver_connected.send"),
            ("src/blinker/base.py", 134, "except TypeError"),
            ("src/blinker/base.py", 136, "self.disconnect"),
            ("src/blinker/base.py", 137, "raise"),
        ),
        (
            ("src/blinker/base.py", 91, 91),
            ("src/blinker/base.py", 129, 137),
        ),
    ),
    (
        "BD05",
        "impact",
        "If we drop the signal name from debug output, which NamedSignal "
        "formatting code and regression assertion would need to change?",
        (
            ("src/blinker/base.py", 478, "def __repr__"),
            ("src/blinker/base.py", 480, "{self.name!r}"),
            ("tests/test_signals.py", 462, "blinker.NamedSignal"),
            ("tests/test_signals.py", 463, "in repr(sig)"),
        ),
        (
            ("src/blinker/base.py", 475, 476),
            ("src/blinker/base.py", 478, 480),
            ("tests/test_signals.py", 461, 463),
        ),
    ),
    (
        "BD06",
        "test",
        "Which test proves a strongly connected function still runs after its "
        "local name is deleted and checks that the stored function is the original?",
        (
            ("tests/test_signals.py", 249, "weak=False"),
            ("tests/test_signals.py", 251, "del received"),
            ("tests/test_signals.py", 256, "assert sentinel"),
            ("tests/test_signals.py", 257, "== [fn_id]"),
        ),
        (
            ("tests/test_signals.py", 240, 241),
            ("tests/test_signals.py", 243, 244),
            ("tests/test_signals.py", 246, 246),
            ("tests/test_signals.py", 248, 249),
            ("tests/test_signals.py", 251, 252),
            ("tests/test_signals.py", 254, 257),
        ),
    ),
    (
        "BD07",
        "bug",
        "A synchronous send raises RuntimeError for an async receiver. "
        "What triggers the error, and where would a supplied adapter take over?",
        (
            ("src/blinker/base.py", 243, "iscoroutinefunction"),
            ("src/blinker/base.py", 244, "_async_wrapper is None"),
            ("src/blinker/base.py", 245, "raise RuntimeError"),
            ("src/blinker/base.py", 247, "_async_wrapper(receiver)"),
        ),
        (
            ("src/blinker/base.py", 204, 204),
            ("src/blinker/base.py", 209, 212),
            ("src/blinker/base.py", 229, 231),
            ("src/blinker/base.py", 242, 245),
            ("src/blinker/base.py", 247, 247),
        ),
    ),
    (
        "BD08",
        "impact",
        "If Signal made doc keyword-only, which subclass constructor call "
        "and which test of positional documentation would break?",
        (
            ("src/blinker/base.py", 73, "def __init__(self, doc"),
            ("src/blinker/base.py", 473, "super().__init__(doc)"),
            ("tests/test_signals.py", 457, 'blinker.Signal("x")'),
            ("tests/test_signals.py", 458, "assert sig.__doc__"),
        ),
        (
            ("src/blinker/base.py", 73, 75),
            ("src/blinker/base.py", 464, 464),
            ("src/blinker/base.py", 472, 473),
            ("tests/test_signals.py", 453, 455),
            ("tests/test_signals.py", 457, 458),
        ),
    ),
)

CHECK = (
    (
        "BC01",
        "definition",
        "Which reset helper can a test use to clear a signal's weak sender "
        "registry and both directions of its routing index in one call?",
        (
            ("src/blinker/base.py", 456, "def _clear_state"),
            ("src/blinker/base.py", 458, "_weak_senders.clear"),
            ("src/blinker/base.py", 460, "_by_sender.clear"),
            ("src/blinker/base.py", 461, "_by_receiver.clear"),
        ),
        (("src/blinker/base.py", 456, 461),),
    ),
    (
        "BC02",
        "definition",
        "Are the two signals for observing receiver connections and "
        "disconnections created lazily? Find both declarations and how they are cached.",
        (
            ("src/blinker/base.py", 41, "@cached_property"),
            ("src/blinker/base.py", 42, "def receiver_connected"),
            ("src/blinker/base.py", 52, "@cached_property"),
            ("src/blinker/base.py", 53, "def receiver_disconnected"),
        ),
        (
            ("src/blinker/base.py", 9, 9),
            ("src/blinker/base.py", 41, 43),
            ("src/blinker/base.py", 50, 50),
            ("src/blinker/base.py", 52, 54),
            ("src/blinker/base.py", 71, 71),
        ),
    ),
    (
        "BC03",
        "caller",
        "Where does registration attach a cleanup callback to a sender's "
        "weak reference? What stops a second subscription from installing it again?",
        (
            ("src/blinker/base.py", 120, "sender_id not in self._weak_senders"),
            ("src/blinker/base.py", 123, "= make_ref("),
            ("src/blinker/base.py", 124, "_make_cleanup_sender"),
        ),
        (
            ("src/blinker/base.py", 89, 89),
            ("src/blinker/base.py", 108, 108),
            ("src/blinker/base.py", 120, 127),
            ("src/blinker/base.py", 414, 419),
            ("src/blinker/base.py", 428, 428),
        ),
    ),
    (
        "BC04",
        "caller",
        "On manual disconnect, where is the notification sent to observers? "
        "Show the checks before dispatch and what gets passed as the event sender.",
        (
            ("src/blinker/base.py", 364, "def disconnect("),
            ("src/blinker/base.py", 383, "in self.__dict__"),
            ("src/blinker/base.py", 384, "receiver_disconnected.receivers"),
            ("src/blinker/base.py", 386, "receiver_disconnected.send(self"),
        ),
        (
            ("src/blinker/base.py", 56, 57),
            ("src/blinker/base.py", 59, 63),
            ("src/blinker/base.py", 364, 366),
            ("src/blinker/base.py", 380, 380),
            ("src/blinker/base.py", 382, 386),
        ),
    ),
    (
        "BC05",
        "dependency",
        "Looking up a bound method twice can produce different objects. "
        "How do connect and disconnect still compute matching receiver keys?",
        (
            ("src/blinker/_utilities.py", 46, "inspect.ismethod"),
            ("src/blinker/_utilities.py", 49, "id(obj.__func__), id(obj.__self__)"),
            ("src/blinker/base.py", 107, "make_id(receiver)"),
            ("src/blinker/base.py", 379, "make_id(receiver)"),
        ),
        (
            ("src/blinker/_utilities.py", 43, 49),
            ("src/blinker/base.py", 12, 12),
            ("src/blinker/base.py", 107, 107),
            ("src/blinker/base.py", 379, 379),
        ),
    ),
    (
        "BC06",
        "dependency",
        "A client calls blinker.signal('ready') without constructing a registry. "
        "Trace that package shortcut to the instance handling the call.",
        (
            ("src/blinker/__init__.py", 8, "import signal"),
            ("src/blinker/base.py", 503, "= Namespace()"),
            ("src/blinker/base.py", 508, "= default_namespace.signal"),
        ),
        (
            ("src/blinker/__init__.py", 8, 8),
            ("src/blinker/__init__.py", 16, 16),
            ("src/blinker/base.py", 499, 500),
            ("src/blinker/base.py", 503, 506),
            ("src/blinker/base.py", 508, 512),
        ),
    ),
    (
        "BC07",
        "bug",
        "After I disconnect the last receiver for a specific sender, "
        "has_receivers_for can still return true. How can an empty bucket pass the check?",
        (
            ("src/blinker/base.py", 315, "if not self.receivers"),
            ("src/blinker/base.py", 324, "in self._by_sender"),
            ("src/blinker/base.py", 396, "[sender_id].discard(receiver_id)"),
            ("src/blinker/base.py", 397, "[receiver_id].discard(sender_id)"),
        ),
        (
            ("src/blinker/base.py", 305, 310),
            ("src/blinker/base.py", 315, 316),
            ("src/blinker/base.py", 318, 319),
            ("src/blinker/base.py", 321, 322),
            ("src/blinker/base.py", 324, 324),
            ("src/blinker/base.py", 395, 397),
        ),
    ),
    (
        "BC08",
        "bug",
        "What happens if a weak receiver is already dead when receivers_for "
        "dereferences it? Find the code that removes the stale entry and skips it.",
        (
            ("src/blinker/base.py", 354, "strong = receiver()"),
            ("src/blinker/base.py", 356, "if strong is None"),
            ("src/blinker/base.py", 357, "self._disconnect"),
            ("src/blinker/base.py", 358, "continue"),
        ),
        (
            ("src/blinker/base.py", 329, 331),
            ("src/blinker/base.py", 347, 348),
            ("src/blinker/base.py", 353, 354),
            ("src/blinker/base.py", 356, 358),
            ("src/blinker/base.py", 360, 362),
        ),
    ),
    (
        "BC09",
        "impact",
        "Suppose disconnect(receiver) only removed the wildcard subscription. "
        "Which loop currently covers all senders, and which assertion would fail "
        "after reconnecting a receiver for a specific sender?",
        (
            ("src/blinker/base.py", 391, "for bucket in self._by_sender.values()"),
            ("src/blinker/base.py", 392, "bucket.discard"),
            ("tests/test_signals.py", 337, "sig.disconnect(received)"),
            ("tests/test_signals.py", 339, "assert sentinel == [123, 123]"),
        ),
        (
            ("src/blinker/base.py", 369, 371),
            ("src/blinker/base.py", 374, 375),
            ("src/blinker/base.py", 388, 392),
            ("src/blinker/base.py", 394, 394),
            ("tests/test_signals.py", 311, 311),
            ("tests/test_signals.py", 329, 331),
            ("tests/test_signals.py", 333, 335),
            ("tests/test_signals.py", 337, 339),
        ),
    ),
    (
        "BC10",
        "impact",
        "What would break in the shared test recorder if synchronous dispatch "
        "passed the sender by keyword? Show the ordinary receiver call and how "
        "the recorder extracts the sender.",
        (
            ("src/blinker/base.py", 249, "receiver(sender, **kwargs)"),
            ("tests/test_signals.py", 29, "def receiver(*sentby"),
            ("tests/test_signals.py", 30, "sentby[0]"),
        ),
        (
            ("src/blinker/base.py", 215, 218),
            ("src/blinker/base.py", 248, 249),
            ("tests/test_signals.py", 19, 20),
            ("tests/test_signals.py", 22, 23),
            ("tests/test_signals.py", 25, 25),
            ("tests/test_signals.py", 29, 30),
            ("tests/test_signals.py", 32, 32),
        ),
    ),
    (
        "BC11",
        "test",
        "Which test checks that a private namespace still contains a signal's "
        "key after the local signal reference is deleted and collection is requested?",
        (
            ("tests/test_signals.py", 207, 'ns.signal("abc")'),
            ("tests/test_signals.py", 212, "del s1"),
            ("tests/test_signals.py", 213, "collect_acyclic_refs()"),
            ("tests/test_signals.py", 216, 'assert "abc" in ns'),
        ),
        (
            ("tests/test_signals.py", 204, 210),
            ("tests/test_signals.py", 212, 213),
            ("tests/test_signals.py", 215, 216),
        ),
    ),
    (
        "BC12",
        "test",
        "Which test listens for disconnect events while a weak receiver goes "
        "out of scope? Show the assertions that the event log stays empty after "
        "collection and after another send.",
        (
            ("tests/test_signals.py", 98, "receiver_disconnected.connect"),
            ("tests/test_signals.py", 112, "del receiver2"),
            ("tests/test_signals.py", 116, "assert len(sentinel) == 0"),
            ("tests/test_signals.py", 120, "assert len(sentinel) == 0"),
        ),
        (
            ("tests/test_signals.py", 86, 88),
            ("tests/test_signals.py", 92, 95),
            ("tests/test_signals.py", 97, 98),
            ("tests/test_signals.py", 107, 109),
            ("tests/test_signals.py", 111, 113),
            ("tests/test_signals.py", 115, 116),
            ("tests/test_signals.py", 118, 120),
        ),
    ),
)
