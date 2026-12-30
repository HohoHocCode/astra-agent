"""No downloads, accelerator, third-party runtime, dataset or local installation."""
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from astra.ledgers import decode_run, read_run
from astra.protocol import CONTEXT, MODEL, AstraError, Completion, Message, Usage, encode
from astra.public_inputs import PINS, checked
from astra.public_pilot import IDS, SELECTION, grade_bfcl, prediction, prompts
from astra.wasm_grade import coverage, prepared, unpack


class PilotTests(unittest.TestCase):
    def test_no_empty_or_unknown_assets(self):
        self.assertEqual(len(PINS), 6)
        for url, pin in PINS.values():
            self.assertEqual(len(bytes.fromhex(pin)), 32)
        with self.assertRaisesRegex(AstraError, "unregistered_asset"):
            checked("other")
        # Windows may supply an 8.3 alias for TEMP. Match the production cache root.
        cache = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        name = next(iter(PINS))
        with patch("astra.public_inputs.CACHE", cache):
            with self.assertRaisesRegex(AstraError, "missing_asset"):
                checked(name)
            for content in (b"", b"mismatch"):
                with self.subTest(content=content):
                    (cache / name).write_bytes(content)
                    with self.assertRaisesRegex(AstraError, "asset_mismatch"):
                        checked(name)
        (cache / "child").mkdir()
        alias = cache / "child" / ".."
        self.assertTrue((alias / name).samefile(cache / name))
        with patch("astra.public_inputs.CACHE", alias):
            with self.assertRaisesRegex(AstraError, "missing_asset"):
                checked(name)

    def test_scope_and_one_question(self):
        self.assertEqual([len(set(ids)) for ids in IDS.values()], [10] * 11)
        self.assertEqual(len(set().union(*IDS.values())), 110)
        for name in SELECTION:
            self.assertEqual(IDS[name], tuple(f"{name}_{i}" for i in range(10, 20)))
        key = IDS["human"][0]
        data = dict(prompt="Implement f.", entry_point="f", canonical_solution="blocked")
        with patch("astra.public_pilot.records", return_value={key: data}):
            req = prompts("human")[0].request
        self.assertEqual(len(req.messages), 2)
        self.assertNotIn("blocked", str(req.wire(True)))

    def test_partial_generated_code_cannot_pass(self):
        answer = Message("assistant", "```python\ndef f(): pass\n```")
        for reason, want in (("length", ""), ("stop", "def f(): pass")):
            result = Completion(answer, reason, Usage(100, 18))
            self.assertEqual(prediction("human", result), want)

    def test_checklist_changes_only_a_fixed_system_message(self):
        lib = dict(ModelStyle=SimpleNamespace(OPENAI_COMPLETIONS="chat"),
                   convert_to_tool=lambda tools, *_: tools, GORILLA_TO_OPENAPI={})
        data = {"parallel_10": dict(function=[dict(type="function", function=dict(name="read"))],
                                     question=[[dict(role="user", content="request")]])}
        with (patch("astra.public_pilot._bfcl", return_value=lib),
              patch("astra.public_pilot.records", return_value=data)):
            first = prompts("parallel")[0].request.wire(True)
            option = prompts("parallel", checklist=True)[0].request.wire(True)
            note = option["messages"].pop(0)
            self.assertEqual(note["role"], "system")
            self.assertNotIn("parallel_10", note["content"])
            self.assertEqual(option, first)
            for name in ("bfcl", "mbpp_a", "human"):
                with self.assertRaisesRegex(AstraError, "checklist_scope"):
                    prompts(name, checklist=True)

    def test_review_is_separate_and_has_identical_task_and_cap(self):
        data = {"Mbpp/61": dict(prompt="Implement f.", entry_point="f")}
        with patch("astra.public_pilot.records", return_value=data):
            first = prompts("mbpp_a")[0].request
            option = prompts("mbpp_a", review=True)[0].request
            self.assertEqual(first.messages[1:], option.messages[1:])
            self.assertNotEqual(first.messages[0], option.messages[0])
            self.assertEqual(first.max_tokens, option.max_tokens)
            for name in ("bfcl", "mbpp", "human", "parallel"):
                with self.assertRaisesRegex(AstraError, "review_scope"):
                    prompts(name, review=True)

    def test_abstention_requires_a_complete_nonempty_non_call(self):
        for reply, finish, expected in [("No suitable tool.", "stop", True),
                                        ("", "stop", False), ("Truncated", "length", False)]:
            result = Completion(Message("assistant", reply), finish, Usage(20, 2))
            value = prediction("irrelevance", result)
            self.assertEqual(grade_bfcl("irrelevance_10", value, "irrelevance")["ok"], expected)
        with self.assertRaises(AstraError):
            grade_bfcl("multiple_10", [], "parallel")

    def test_partial_reference_is_never_counted_as_a_full_success_or_error(self):
        key = "Mbpp/389"
        item = dict(prompt="safe", entry_point="f", atol=0, canonical_solution="example",
                    base_input=[[4]], plus_input=[[1], [20], [21], [33]])
        with patch("astra.wasm_grade.records", return_value={key: item}):
            rows = prepared("mbpp_a", {key: ""})
            self.assertEqual(rows[0]["plus"], [[1], [20]])
            full = prepared("mbpp_a", {key: ""}, full_reference=True)
            self.assertEqual(full[0]["plus"], item["plus_input"])
        for passed in (True, False):
            grades = [dict(key=key, ok=passed, base=dict(passed=1, total=1),
                           plus=dict(passed=2 if passed else 0, total=2))]
            result = coverage(rows, grades)
            self.assertEqual((result["fully_graded"], result["passed"]), (0, 0))
            self.assertEqual(result["partial_exclusions"], {key: 2})
            self.assertIsNone(grades[0]["ok"])
            self.assertEqual(grades[0]["partial_ok"], passed)
        with self.assertRaises(AstraError):
            coverage(rows, [])

    def test_only_registered_ledgers(self):
        for value in ("../public.jsonl", "public-1.jsonl", "public-12.txt"):
            with self.assertRaisesRegex(AstraError, "run_name"):
                read_run(value)

    def test_no_partial_or_inconsistent_ledger(self):
        guard = dict(peak_temp_c=70, peak_vram_mib=5100, min_avail_phys_gib=1.61,
                     min_commit_margin_gib=4, min_c_free_gib=9)
        release = dict(clean=True, turns=1, guard=guard, cross_checked=True)
        turn = dict(key="turn1", wall_s=8, trim=dict(status="ok"))
        rows = [dict(operation="public", screen={"candidate": True}),
                dict(startup=dict(authenticated=True, unkeyed_status=401, model=MODEL, context=CONTEXT)),
                dict(case="x", result=dict(ok=True), rows=[turn]), dict(release=release)]

        def blob(items):
            return b"".join(encode(row) + b"\n" for row in items)
        self.assertEqual(decode_run(blob(rows), "public")[1][0]["case"], "x")
        for bad in [blob(rows)[:-1], blob(rows[:-1]), blob(rows[:-1] + [dict(aborted=True)]),
                    blob(rows[:-1] + [dict(release=dict(release, turns=2))])]:
            with self.assertRaises(AstraError):
                decode_run(bad, "public")
        for delta in [dict(cross_checked=False), dict(clean=False), dict(guard={}),
                      dict(guard=dict(guard, peak_vram_mib=5180)),
                      dict(guard=dict(guard, min_avail_phys_gib=1.59))]:
            with self.assertRaises(AstraError):
                decode_run(blob(rows[:-1] + [dict(release=dict(release, **delta))]), "public")
        turn["trim"]["status"] = "failed"
        with self.assertRaisesRegex(AstraError, "turn_unverified"):
            decode_run(blob(rows), "public")

    def test_bundle_extraction_is_bounded(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as bundle:
            bundle.writestr("lib/../outside", "refused")
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(AstraError, "bundle_path"):
                unpack(data.getvalue(), Path(td) / "target", ("lib/",))
            self.assertFalse((Path(td) / "outside").exists())
