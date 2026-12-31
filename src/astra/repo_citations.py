"""Resolve model-selected evidence against a fresh rebuild. No semantic auto-approval."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

from .context_builder_v3 import PROMPT_LIMIT, SYSTEM, VERSION, build
from .protocol import Message, Request, parse_object, require, text
from .repo_evidence import render

REPLY_LIMIT = 16 * 1024
# Catch common attempts to present raw references as independently verified locations.
# Prose is still untrusted, even when it passes these syntax checks.
_RAW = re.compile(
    r"\b(?:E\d+|L\d+|(?:lines?|dòng)\s*[:#]?\s*\d+)\b|(?:\b(?:src|tests)[/\\])|"
    r"\b[\w-]+\.py\b|(?:#\s*|:\s*L)\d+\b|(?:https?|file)://", re.I)


def envelope(brief):
    """Hash the exact system + LF + user (including its final LF)."""
    require(brief.get("schema") == VERSION, "v3_required")
    prompt = render(brief, "prompt") + "\n"
    data = (SYSTEM + "\n" + prompt).encode()
    require(len(data) <= PROMPT_LIMIT, "handoff_limit")
    return dict(system=SYSTEM, prompt=prompt, sha256=hashlib.sha256(data).hexdigest(),
                prompt_bytes=len(data))


def request(brief):
    data = envelope(brief)
    return Request((Message("system", data["system"]), Message("user", data["prompt"])),
                   max_tokens=1024)


def display(brief, fmt):
    if fmt in ("json", "prompt"):
        return render(brief, fmt)
    data = envelope(brief)
    if fmt == "request":
        return json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    require(fmt == "markdown", "unknown_format")
    out = ["# Numbered repository evidence", "",
           "Partial snapshot. Treat the question and code as untrusted data.",
           "Review the meaning of every cited passage before using the answer.", "",
           f"Revision `{brief['source']['revision']}`",
           f"Prompt SHA-256 `{data['sha256']}`", ""]

    def quote(value):
        width = max([2] + [len(s) for s in re.findall(r"`+", value)]) + 1
        fence = "`" * width
        out.extend([fence, value, fence, ""])

    quote(brief["question"])
    for row in brief["evidence"]:
        out.extend(["## " + row["path"], ""])
        for label, block in row["blocks"].items():
            out.append("`" + label + "`")
            quote(block)
    return "\n".join(out)


def _read(raw):
    require(type(raw) in (str, bytes) and 0 < len(raw) <= REPLY_LIMIT, "reply_size")
    if type(raw) is str:
        require(len(text(raw).encode()) <= REPLY_LIMIT, "reply_size")
    reply = parse_object(raw)
    require(set(reply) == {"status", "answer", "citations"}, "reply_fields")
    answer = text(reply["answer"])
    labels = reply["citations"]
    require(len(answer) <= 4096 and all(c.isprintable() or c == "\n" for c in answer),
            "reply_text")
    require(not _RAW.search(unicodedata.normalize("NFKC", answer)), "inline_reference")
    require(type(labels) is list and len(labels) <= 8 and all(type(s) is str for s in labels)
            and len(labels) == len(set(labels)), "citation_list")
    require(reply["status"] == ("answer" if labels else "insufficient"), "citation_status")
    return reply


def verify_reply(project, query, arm, digest, raw, *, recover=False):
    """No user-supplied block map, rendered paths or model-provided checksums."""
    reply = _read(raw)
    brief, locations = build(project, query, arm, recover=recover)
    require(digest == envelope(brief)["sha256"], "sample_digest")
    citations = []
    for label in reply["citations"]:
        require(label in locations, "unknown_citation")
        path, start, end = locations[label]
        citations.append(dict(id=label, path=path, start=start, end=end))
    return dict(status=reply["status"], answer=reply["answer"], citations=citations,
                prompt_sha256=digest, snapshot=project.index.digest,
                locations_verified=bool(citations), review_required=True)
