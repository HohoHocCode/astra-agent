"""One-shot Repowise v0.66.0 CLI queries. Never trust returned source text."""
from __future__ import annotations

import re
import time

from .protocol import AstraError, parse_object, require
from .repo_provider import Observation, identifier, question, source_path
from .retrieval_router import RELATIONAL, relational
from .task_analyzer import analyze

FULL = ("--no-workspace", "--full")
MAX_RESPONSE = 512 * 1024
WORDS = re.compile(r"[A-Za-z_]\w*", re.ASCII)
PRIVATE_OMISSIONS = "private files (.env, keys, secrets)"


def _dict(value):
    require(type(value) is dict, "provider_schema")
    return value


def _rows(value):
    require(type(value) is list and len(value) <= 500, "provider_schema")
    return value


def _check(data, revision):
    """Do not interpret operational failures, drift or omissions as an empty answer."""
    meta = _dict(data.get("_meta", {}))
    for section in (data, meta):
        require(not section.get("error"), "provider_error")
        require(not any(v for k, v in section.items() if k.endswith("degraded")),
                "provider_degraded")
        require(not any(section.get(k) for k in ("stale_warning", "index_behind",
                                                 "working_tree_dirty", "is_stale")),
                "provider_stale")
        require(not section.get("ambiguous") and not section.get("ignored_arguments"),
                "provider_ambiguous")
        # v0.66 emits a boolean on the response, but uses a human-readable
        # completion note on _meta. The fixed projection contains no private files.
        complete = section.get("complete", True)
        descriptive = (section is meta and type(complete) is str and
                       complete.startswith("Complete: "))
        skipped = section.get("not_searched")
        require((complete is True or descriptive) and
                (not skipped or skipped == PRIVATE_OMISSIONS) and not any(section.get(k) for k in
                ("omitted", "truncated", "dropped_targets", "dropped_symbols", "dropped_blocks",
                 "continuation", "continuation_token", "omission_marker",
                 "lines_omitted")), "provider_partial")
        for k in ("indexed_commit", "live_head"):
            if section.get(k):
                # Only the metadata display field is abbreviated. status and
                # the Git pointer independently require the full 40 characters.
                require(section[k] == revision or (section is meta and
                        len(revision) == 40 and section[k] == revision[:12]), "provider_stale")
    return data


def decode(raw, revision):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_RESPONSE, "provider_size")
    return _check(parse_object(raw), revision)


def search_terms(query):
    """Choose a literal identifier or up to six words. Pass no user-provided CLI syntax."""
    words = WORDS.findall(question(query))
    for word in words:
        if len(word) >= 3 and ("_" in word or re.search(r"[a-z][A-Z]", word)):
            return "symbol", word
    relevant = [w for w in words if analyze(w) and not analyze(w) & RELATIONAL]
    require(relevant or words, "provider_no_terms")
    if len(words) == 1:
        return "symbol", words[0]
    return "fulltext", " ".join((relevant or words)[:6])


def candidates(index, data):
    """Read only file identities, dropping repeated symbols in the same file."""
    paths = {}
    require(any(k in data for k in ("results", "candidates", "lines")), "provider_schema")
    for key in ("results", "candidates", "lines"):
        for row in _rows(data.get(key, [])):
            if key == "candidates" and type(row) is str:
                path = row
            else:
                row = _dict(row)
                path = row.get("target_path") or row.get("path") or row.get("file_path")
                require(not row.get("ambiguous"), "provider_ambiguous")
            paths[source_path(index, path)] = None
    return tuple(paths)[:20]


def related(index, target, data):
    cards = _dict(data.get("targets"))
    require(set(cards) == {target}, "provider_target")
    card = _dict(cards[target])
    require(not any(card.get(k) for k in ("error", "resolved_to", "did_you_mean",
                                          "ambiguous", "omission_marker", "truncated")),
            "provider_target")
    require(not any(card.get(k) for k in ("dropped_symbols", "dropped_blocks",
                                         "callers_truncated", "callees_truncated")),
            "provider_partial")
    freshness = _dict(card.get("freshness", {}))
    require(not freshness.get("is_stale") and freshness.get("working_tree") != "modified",
            "provider_stale")
    rows = {}
    for key in ("callers", "callees"):
        rows[key] = tuple(dict.fromkeys(source_path(index, _dict(r).get("file"))
                                        for r in _rows(card.get(key, []))))
    return rows


def validate_status(data, head):
    require(data.get("indexed") is True and data.get("database_found") is True,
            "not_indexed")
    require(data.get("mapping_valid") is True and not data.get("incomplete") and
            not data.get("stuck_update_lock"), "provider_incomplete")
    require(_dict(data.get("state")).get("last_sync_commit") == head, "provider_stale")
    return {"indexed": True, "revision": head, "scope": data.get("index_scope")}


def _count(value):
    require(value is None or type(value) is int and 0 <= value <= 100000, "provider_schema")
    return value


def validate_completion(raw):
    require(type(raw) is bytes and len(raw) <= 2 * 1024 * 1024, "provider_size")
    events = [parse_object(line) for line in raw.splitlines() if line.strip()]
    require(events, "provider_incomplete")
    done = events[-1]
    event = done.get("event") or done.get("type")
    if event == "summary":
        require(done.get("v") == 1 and done.get("status") == "ready", "provider_incomplete")
        require(not done.get("files_written") and not done.get("restart_hosts"),
                "unexpected_wiring")
    else:
        require(event == "done" and done.get("ok", True) is True and not done.get("error"),
                "provider_incomplete")
    require(not any(event.get("degraded") for event in events), "provider_degraded")
    return done


class Adapter:
    """A transport is bound to one disposable, independently checked Git checkout."""
    def __init__(self, index, transport):
        self.index = index
        self.transport = transport
        self._ready = False
        self.calls = 0

    def _read(self, *args):
        self.calls += 1
        body = self.transport.read(args)
        return decode(body, self.transport.head)

    def status(self):
        self._ready = False
        self.transport.verify(self.index)
        report = validate_status(self._read("status", ".", "--no-workspace", "--format", "json"),
                                 self.transport.head)
        self._ready = True
        return report

    def _ensure(self):
        if not self._ready:
            self.status()
        else:
            self.transport.verify(self.index)

    def context(self, path, name=None):
        source_path(self.index, path)
        if name is not None:
            identifier(self.index, path, name)
        target = path if name is None else path + "::" + name
        self._ensure()
        data = self._read("context", target, "--include", "callers", "--include", "callees", *FULL)
        return related(self.index, target, data)

    def search(self, query):
        mode, term = search_terms(query)
        self._ensure()
        data = self._read("search", term, "--mode", mode, "--limit", "10", *FULL)
        if mode == "symbol":
            require(data.get("exact_match", True) is True, "no_exact_symbol")
        return candidates(self.index, data)

    def symbol(self, path, name):
        definition = identifier(self.index, path, name)
        self._ensure()
        data = self._read("symbol", path + "::" + name, *FULL)
        require(data.get("verified") is True and not data.get("candidates"), "unverified_symbol")
        file = data.get("file") or data.get("path") or data.get("file_path")
        start = data.get("symbol_start_line", data.get("start_line"))
        end = data.get("symbol_end_line", data.get("end_line"))
        require(file == path and type(start) is int and type(end) is int and
                (start, end) == (definition.start, definition.end), "unverified_symbol")
        return dict(path=path, name=name, start=start, end=end,
                    text=self.index.lines(path, start, end))

    def inspect(self, action, path):
        """History and test hints are descriptive only. Never dispatch returned commands."""
        require(action in ("why", "risk", "impacted-tests"), "unknown_operation")
        source_path(self.index, path)
        self._ensure()
        if action == "impacted-tests":
            data = self._read(action, "HEAD", "--format", "json")
            tests = [source_path(self.index, name) for name in _rows(
                _dict(data.get("selected")).get("test_files", []))]
            require(all(t.startswith("tests/") for t in tests), "invalid_test")
            measured = data.get("map_current") is True and data.get("map_empty") is False
            return dict(test_files=tests, whole_commit=True, projection_only=True,
                        run_all=not measured or data.get("run_all") is not False or not tests,
                        measured=measured, executed=False)
        report = dict(path=path, kind=action, projection_only=True, upstream_history=False)
        if action == "risk":
            data = self._read(action, "--target", path, "--changed-file", path, "--full")
            targets = _dict(data.get("targets"))
            require(set(targets) == {path}, "provider_target")
            card = _dict(targets[path])
            require(not card.get("error") and card.get("resolved") is not False and
                    not card.get("omission_marker") and not card.get("truncated"),
                    "provider_target")
            return dict(**report, hypothetical_change=path,
                        direct_dependents=_count(card.get("dependents_count")),
                        projection_commits=_count(card.get("commit_count_total")),
                        cochange_hints=len(_rows(card.get("co_change_partners", []))))
        data = self._read(action, path, *FULL)
        require(data.get("path") == path, "provider_target")
        origin = _dict(data.get("origin_story") or {})
        return dict(**report, projection_commits=_count(origin.get("total_commits")),
                    decisions=len(_rows(data.get("decisions") or [])),
                    rationale_verified=False)

    def observe(self, query):
        question(query)
        started, calls = time.monotonic(), self.calls
        paths, reason = (), ""
        try:
            hits = self.search(query)
            if hits and relational(query):
                mode, term = search_terms(query)
                matches = [s.name for s in self.index.symbols[hits[0]]
                           if mode == "symbol" and s.name.split(".")[-1] == term]
                edges = self.context(hits[0], matches[0] if len(matches) == 1 else None)
                hits = tuple(dict.fromkeys((hits[0], *edges["callers"], *edges["callees"],
                                            *hits[1:])))[:20]
            self.transport.verify(self.index)
            paths = hits
        except AstraError as error:
            self._ready = False
            reason = error.code
        except OSError:
            self._ready = False
            reason = "provider_io"
        return Observation(self.index.digest, query, paths, reason, self.calls - calls,
                           round(1000 * (time.monotonic() - started), 3), self.transport.peak_mib)
