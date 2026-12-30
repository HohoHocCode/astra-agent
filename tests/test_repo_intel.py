"""Fixture-only boundary checks. No Git checkout, installation, network or provider."""
import hashlib
import io
import json
import unittest
from zipfile import ZipFile, ZipInfo
from dataclasses import replace
from unittest.mock import patch

from astra.investigation import ReadTools, investigate
from astra.protocol import AstraError, encode
from astra.repo_evidence import packet, render, verify
from astra.repo_provider import Observation, project_from_files, question
from astra.repo_samples import fixture, sample_files
from astra.repo_sources import INVENTORY, PINS, plain_member, read_public
from astra.repo_tasks import tasks, validate_anchors
from astra.repowise_adapter import (Adapter, MAX_RESPONSE, candidates, decode, related,
                                    search_terms, validate_completion, validate_status)
from astra.retrieval_router import ARMS, Router, fuse

RULE = "src/orchard/rules.py"
INTAKE = "src/orchard/intake.py"
TEST = "tests/test_orchard.py"
QUERY = "Where is validate_pear defined?"
HEAD = "1" * 40
HEALTHY = dict(indexed=True, database_found=True, mapping_valid=True,
               state={"last_sync_commit": HEAD})


class Stub:
    head = HEAD
    peak_mib = 0.1

    def __init__(self):
        self.commands = []
        self.answers = dict(status=HEALTHY,
                            search={"results": [{"path": RULE, "text": "untrusted"}]},
                            context={"targets": {RULE: {"callers": [{"file": INTAKE}]}}},
                            symbol={"file": RULE, "verified": True, "body": "untrusted",
                                    "start_line": 1, "end_line": 2})

    def verify(self, index):
        index.assert_same(index.files)

    def read(self, args):
        self.commands.append(args)
        return encode(self.answers[args[0]])


class RepoContracts(unittest.TestCase):
    def setUp(self):
        self.project = fixture()
        self.index = self.project.index
        self.stub = Stub()
        self.tool = Adapter(self.index, self.stub)
        self.router = Router(self.index, QUERY, self.tool)

    def test_registered_partitions(self):
        for name, size, dev in (("fixture", 24, 12), ("blinker", 10, 4), ("hooks", 10, 4)):
            group = tasks(name)
            self.assertEqual(len({r.key for r in group}), size)
            self.assertEqual(sum(t.split == "dev" for t in group), dev)
            self.assertTrue(all(t.query and t.anchors for t in group))

    def test_history_omits_authors_and_unsupported_rationale(self):
        self.stub.answers["why"] = {"path": RULE, "origin_story": {
            "total_commits": 1, "primary_author": "omitted"}, "decisions": []}
        report = self.tool.inspect("why", RULE)
        self.assertEqual(report["projection_commits"], 1)
        self.assertFalse(report["upstream_history"] or report["rationale_verified"])
        self.assertNotIn("omitted", str(report))

    def test_risk_counts_have_strict_types(self):
        card = {"dependents_count": 2, "commit_count_total": 1, "primary_owner": "omitted"}
        self.stub.answers["risk"] = {"targets": {RULE: card}}
        report = self.tool.inspect("risk", RULE)
        self.assertEqual(report["direct_dependents"], 2)
        self.assertTrue(report["projection_only"])
        self.assertNotIn("omitted", str(report))
        card["dependents_count"] = True
        with self.assertRaisesRegex(AstraError, "provider_schema"):
            self.tool.inspect("risk", RULE)

    def test_unrelated_risk_answer(self):
        self.stub.answers["risk"] = {"targets": {INTAKE: {}}}
        with self.assertRaisesRegex(AstraError, "provider_target"):
            self.tool.inspect("risk", RULE)
        validate_anchors("fixture", sample_files())

    def test_reject_wrong_anchor(self):
        with self.assertRaisesRegex(AstraError, "invalid_anchor"):
            validate_anchors("fixture", {RULE: "pass\n"})

    def test_unsupported_project(self):
        with self.assertRaisesRegex(AstraError, "unknown_project"):
            project_from_files("/tmp", sample_files())

    def test_reject_new_file_upstream(self):
        with self.assertRaisesRegex(AstraError, "source_inventory"):
            project_from_files("blinker", sample_files())

    def test_archive_is_checked_before_use(self):
        with self.assertRaisesRegex(AstraError, "invalid_archive"):
            read_public("hooks", b"not an archive")

    def test_vanilla_git_zip_and_explicit_regular_modes(self):
        member = ZipInfo(RULE)
        for mode in (0, 0o100644, 0o100755):
            member.external_attr = mode << 16
            self.assertTrue(plain_member(member))
        for flags in (0o120777 << 16, 0o040755 << 16, 0x400, 0x10):
            member.external_attr = flags
            self.assertFalse(plain_member(member))

    def test_archive_must_have_exact_source_and_license_blobs(self):
        def archive(source, license_text):
            raw = io.BytesIO()
            with ZipFile(raw, "w") as out:
                for path, content in ((RULE, source), ("LICENSE", license_text)):
                    entry = ZipInfo("example-test/" + path)
                    entry.external_attr = 0x20  # Regular DOS entry, no Unix mode
                    out.writestr(entry, content)
            return raw.getvalue()

        def blob(data):
            return hashlib.sha1(f"blob {len(data)}\0".encode() + data,
                                usedforsecurity=False).hexdigest()
        inventory = {RULE: blob(b"pass"), "LICENSE": blob(b"MIT")}
        digest = hashlib.sha256(json.dumps(inventory, sort_keys=True,
                                          separators=(",", ":")).encode()).hexdigest()
        with patch.dict(PINS, {"sample": ("owner/example", "test", 1, 4)}), patch.dict(
                INVENTORY, {"sample": ("LICENSE", digest)}):
            self.assertEqual(read_public("sample", archive("pass", "MIT")), {RULE: "pass"})
            for source, license_text in (("edit", "MIT"), ("pass", "other")):
                with self.assertRaisesRegex(AstraError, "source_mismatch"):
                    read_public("sample", archive(source, license_text))

    def test_disallowed_file_not_admitted(self):
        project = project_from_files("fixture", {RULE: "pass\n", "tests/a-b/x.py": "x=1"})
        self.assertEqual(project.excluded, ("tests/a-b/x.py",))
        self.assertNotIn(project.excluded[0], project.index.files)

    def test_question_boundaries(self):
        for bad in ("", "   ", "-x", "look\nnext", "Q" * 513, "abc\0xyz", "the"):
            with self.subTest(bad=bad[:8]), self.assertRaises(AstraError):
                question(bad)

    def test_command_is_data(self):
        self.tool.observe("find validate_pear; echo stop && `other`")
        self.assertEqual(self.stub.commands[1], ("search", "validate_pear", "--mode", "symbol",
                                               "--limit", "10", "--no-workspace", "--full"))
        self.assertEqual(search_terms("find the release ticket"), ("fulltext", "release ticket"))

    def test_unknown_command(self):
        with self.assertRaisesRegex(AstraError, "unknown_operation"):
            self.tool.inspect("ask", RULE)
        self.assertEqual(self.stub.commands, [])

    def test_status_rejects_missing_or_incomplete_data(self):
        for key, value in (("indexed", False), ("mapping_valid", False),
                           ("incomplete", {"reason": "interrupted"}), ("database_found", False),
                           ("stuck_update_lock", True)):
            with self.subTest(key=key), self.assertRaises(AstraError):
                validate_status({**HEALTHY, key: value}, HEAD)

    def test_stale_head(self):
        with self.assertRaisesRegex(AstraError, "provider_stale"):
            validate_status(HEALTHY, "2" * 40)

    def test_progress_requires_clean_done(self):
        self.assertEqual(validate_completion(b'{"event":"done","ok":true}')["ok"], True)
        for body in (b"", b'{"event":"other"}', b'{"event":"done","ok":false}',
                     b'{"event":"done","degraded":["history"]}'):
            with self.assertRaises(AstraError):
                validate_completion(body)

    def test_indexer_requires_ready_summary_without_wiring(self):
        ready = dict(event="summary", v=1, status="ready", files_written=[])
        self.assertEqual(validate_completion(encode(ready)), ready)
        for changes in (dict(status="degraded"), dict(files_written=["CLAUDE.md"]), dict(v=3)):
            with self.assertRaises(AstraError):
                validate_completion(encode({**ready, **changes}))

    def test_invalid_json(self):
        for raw in (b"[]", b"x", b"\xff", b'{"a":1,"a":2}', b'{"score":NaN}'):
            with self.assertRaises(AstraError):
                decode(raw, HEAD)

    def test_payload_limit(self):
        with self.assertRaisesRegex(AstraError, "provider_size"):
            decode(b" " * (MAX_RESPONSE + 1), HEAD)

    def test_partial_payloads(self):
        for key in ("degraded", "history_degraded", "stale_warning", "index_behind",
                    "omitted", "dropped_targets", "working_tree_dirty", "ignored_arguments",
                    "truncated", "ambiguous", "error", "live_head", "dropped_symbols",
                    "dropped_blocks", "not_searched", "lines_omitted", "continuation"):
            with self.subTest(key=key), self.assertRaises(AstraError):
                decode(encode({"_meta": {key: "value"}}), HEAD)
        with self.assertRaisesRegex(AstraError, "provider_partial"):
            decode(encode({"complete": False, "results": [{"path": RULE}]}), HEAD)

    def test_fuzzy_neighbor_is_not_an_exact_symbol(self):
        self.stub.answers["search"]["exact_match"] = False
        result = self.router.select("fusion")
        self.assertEqual(result.used, "graph")
        self.assertEqual(result.reason, "no_exact_symbol")

    def test_abbreviated_display_metadata_and_literal_private_file_notice(self):
        self.stub.answers["search"].update(
            complete=True, not_searched="private files (.env, keys, secrets)",
            _meta={"indexed_commit": HEAD[:12], "live_head": HEAD[:12],
                   "complete": "Complete: 1 symbol body served whole from live source."})
        self.assertEqual(self.tool.search(QUERY), (RULE,))
        self.stub.answers["search"]["not_searched"] = "src/orchard/intake.py"
        with self.assertRaisesRegex(AstraError, "provider_partial"):
            self.tool.search(QUERY)

    def test_abbreviation_is_never_enough_for_status(self):
        bad = dict(HEALTHY, state={"last_sync_commit": HEAD[:12]})
        with self.assertRaisesRegex(AstraError, "provider_stale"):
            validate_status(bad, HEAD)
        for partial in (HEAD[:11], HEAD[:13], "0" * 12):
            with self.assertRaisesRegex(AstraError, "provider_stale"):
                decode(encode({"_meta": {"live_head": partial}}), HEAD)
        with self.assertRaisesRegex(AstraError, "provider_stale"):
            decode(encode({"indexed_commit": HEAD[:12]}), HEAD)
        with self.assertRaisesRegex(AstraError, "provider_partial"):
            decode(encode({"_meta": {"complete": "Partial: truncated"}}), HEAD)

    def test_no_unregistered_path(self):
        for path in ("../x.py", "unknown.py", "/home/a.py", "src/orchard/RULES.py", None):
            with self.assertRaisesRegex(AstraError, "path_not_available"):
                candidates(self.index, {"results": [{"path": path}]})

    def test_duplicate_symbol_is_one_file(self):
        rows = dict(results=[dict(path=RULE), dict(target_path=RULE)], lines=[dict(path=INTAKE)])
        self.assertEqual(candidates(self.index, rows), (RULE, INTAKE))

    def test_no_silent_redirect(self):
        for bad in (dict(targets={INTAKE: {}}), dict(targets={RULE: dict(resolved_to=RULE)}),
                    dict(targets={RULE: dict(freshness=dict(is_stale=True))})):
            with self.assertRaises(AstraError):
                related(self.index, RULE, bad)

    def test_symbol_uses_canonical_source(self):
        result = self.tool.symbol(RULE, "validate_pear")
        self.assertNotIn("untrusted", result["text"])
        self.assertIn("type(units)", result["text"])

    def test_symbol_wrong_line_or_file(self):
        for key, value in (("end_line", 1), ("verified", False), ("file", INTAKE),
                           ("candidates", [1]), ("start_line", True)):
            with self.subTest(key=key), patch.dict(self.stub.answers["symbol"], {key: value}):
                with self.assertRaises(AstraError):
                    self.tool.symbol(RULE, "validate_pear")

    def test_symbol_unknown_without_provider(self):
        with self.assertRaises(AstraError):
            self.tool.symbol(RULE, "run")
        self.assertFalse(self.stub.commands)

    def test_test_hint_is_not_execution(self):
        self.stub.answers["impacted-tests"] = {"selected": {"test_files": [TEST]}}
        info = self.tool.inspect("impacted-tests", RULE)
        self.assertTrue(info["run_all"])
        self.assertFalse(info["measured"])
        self.assertFalse(info["executed"])

    def test_relationship_expansion(self):
        target = RULE + "::validate_pear"
        self.stub.answers["context"] = {"targets": {target: {"callers": [{"file": INTAKE}]}}}
        observed = self.tool.observe("Find caller of validate_pear")
        self.assertEqual(observed.paths, (RULE, INTAKE))
        self.assertEqual(observed.calls, 3)
        self.assertEqual(self.stub.commands[-1][1], target)

    def test_context_does_not_invent_a_symbol_in_another_file(self):
        with self.assertRaisesRegex(AstraError, "ambiguous_symbol"):
            self.tool.context(INTAKE, "validate_pear")
        self.assertFalse(self.stub.commands)

    def test_only_one_observation_per_question(self):
        for method in ARMS:
            self.router.select(method)
            self.router.context(method)
        self.assertEqual([s[0] for s in self.stub.commands], ["status", "search"])

    def test_router_serves_read_tools(self):
        tools = ReadTools(self.router, QUERY, "fusion", "micro")
        report = investigate(tools)
        self.assertEqual(report["calls"], 4)
        self.assertIn(RULE, report["answer"])
        self.assertEqual(len(self.stub.commands), 2)

    def test_direct_mode_never_calls_provider(self):
        result = self.router.select("routed")
        self.assertEqual(result.used, "graph")
        self.assertEqual(result.reason, "direct")
        self.assertFalse(self.stub.commands)

    def test_rrf_tie_is_stable(self):
        hits = self.router.select("graph").hits[:2]
        self.assertEqual(len(hits), 2)
        merged = fuse(hits, hits[::-1])
        self.assertEqual([h.path for h in merged], sorted(h.path for h in hits))

    def test_relations_do_not_bypass_provider_on_native_stop_words(self):
        for text in ("Trace validate_pear through intake", "What uses validate_pear?",
                     "Hàm nào gọi validate_pear?", "Thay đổi validate_pear ảnh hưởng chỗ nào?"):
            result = Router(self.index, text).select("routed")
            self.assertEqual(result.reason, "not_configured")

    def test_search_exports_paths_without_provider_prose(self):
        self.assertEqual(self.tool.search("Tìm validate_pear"), (RULE,))
        self.assertEqual(self.stub.commands[-1][1], "validate_pear")

    def test_packet_has_verifiable_definition_locations(self):
        result = packet(self.project, self.router, "graph")
        self.assertGreater(len(result["definitions"]), 0)
        self.assertIn("root_cause_unconfirmed", result["uncertainties"])
        for item in result["definitions"]:
            n = item["line"]
            self.assertIn(item["name"], self.index.lines(item["path"], n, n))
        for path, target in result["imports"]:
            self.assertIn(target, self.router.graph.forward[path])

    def test_vietnamese_prompt_round_trip(self):
        text = "Hàm nào gọi validate_pear?"
        report = packet(self.project, Router(self.index, text), "graph")
        wire = (render(report, "prompt") + "\n").encode("utf-8")
        self.assertEqual(json.loads(wire)["question"], text)
        self.assertLessEqual(len(wire), 12 * 1024)

    def test_no_work_on_native_route(self):
        for method in ("graph", "bm25"):
            self.assertEqual(list(self.router.rank(QUERY, method)),
                             self.router.native.rank(QUERY, method))
        self.assertFalse(self.stub.commands)

    def test_no_provider_is_reported(self):
        report = packet(self.project, Router(self.index, QUERY), "fusion")
        self.assertTrue(report["fallback"])
        self.assertEqual(report["reason"], "not_configured")

    def test_missing_and_zero_hits_differ(self):
        self.stub.answers["search"] = {"results": []}
        self.assertEqual(self.router.select("repowise").reason, "no_candidates")
        self.stub.answers["status"] = {"indexed": False}
        tool = Adapter(self.index, self.stub)
        self.assertEqual(Router(self.index, QUERY, tool).select("repowise").reason, "not_indexed")

    def test_timeout_fallback(self):
        with patch.object(self.stub, "read", side_effect=TimeoutError("private")):
            result = self.router.select("fusion")
        self.assertEqual(result.used, "graph")
        self.assertEqual(result.reason, "provider_io")

    def test_no_replay_across_queries_or_sources(self):
        base = Observation(self.index.digest, QUERY, (RULE,))
        for datum in (replace(base, query="abc"), replace(base, snapshot="abc"),
                      replace(base, paths=(RULE, RULE)), replace(base, reason="failure")):
            with self.assertRaises(AstraError):
                datum.validate(self.index, QUERY)

    def test_evidence_bound_to_snapshot(self):
        with self.assertRaisesRegex(AstraError, "wrong_revision"):
            packet(replace(self.project, revision="unknown"), self.router, "graph")

    def test_evidence_tamper(self):
        chosen = self.router.select("fusion")
        ctx = self.router.context("fusion")
        ctx["evidence"][0]["snippets"][0]["text"] = "forged"
        with self.assertRaises(AstraError):
            verify(self.index, ctx, chosen)

    def test_handoff_formats_and_budget(self):
        result = packet(self.project, self.router, "repowise")
        self.assertIn(RULE, render(result, "markdown"))
        self.assertNotIn("untrusted", render(result))
        self.assertTrue(json.loads(render(result, "prompt"))["review_required"])
        with self.assertRaisesRegex(AstraError, "handoff_limit"):
            render({**result, "notes": "à" * 6200}, "prompt")

    def test_fenced_question(self):
        report = packet(self.project, Router(self.index, "Show ``` example"), "graph")
        self.assertIn("````\nShow ``` example\n````", render(report, "markdown"))
