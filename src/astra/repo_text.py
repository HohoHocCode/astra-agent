"""Optional, private text measurements. Keep model accounting strictly separate."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import secrets

from .protocol import AstraError, parse_object, require
from .repo_sources import ROOT

MAX_SAMPLE = 2 * 1024 * 1024
FINGERPRINTS = {
    "tokenizer.json": "eafa058000d134dd645a882c19d813c65712f4158c3fe2ecc04ee8eee4540fae",
    "merges.txt": "080cf95432173729d160346b7882bd2a644b07f7a3813a3eb73f4e66787bfde9",
    "vocab.json": "4ba64f0332abcfb0b600b7df1537d1e836e68009d5fb7cdb77339738dc6365c4",
}


def _file(key):
    require(type(key) is str and re.fullmatch("[a-f0-9]{16}", key), "invalid_sample")
    path = ROOT / "measurements" / (key + ".json")
    require(path.resolve() == path, "invalid_cache")
    return path


def save_text(rows):
    """Save only explicit benchmark samples. No retrieval or public report reads them."""
    path = _file(secrets.token_hex(8))
    wire = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    require(len(wire) <= MAX_SAMPLE, "sample_size")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(wire)
    return {"sample": path.stem, "sha256": hashlib.sha256(wire).hexdigest()}


def read_text(key):
    path = _file(key)
    require(path.is_file() and 0 < path.stat().st_size <= MAX_SAMPLE, "invalid_sample")
    wire = path.read_bytes()
    data = parse_object(wire)
    require(1 <= len(data) <= 100 and all(re.fullmatch("[a-zA-Z0-9._-]{1,80}", k) and
            type(v) is str and len(v) <= 65536 for k, v in data.items()), "invalid_sample")
    return data, hashlib.sha256(wire).hexdigest()


def load_counter():
    """Use the registered byte-level BPE tables only, without a model, weights or chat template."""
    from importlib.metadata import version, PackageNotFoundError
    try:
        require(version("tokenizers") == "0.22.2", "counter_version")
        from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers as pre
    except (PackageNotFoundError, ImportError):
        raise AstraError("counter_missing") from None
    base = ROOT / "tokenizer"
    for name, expected in FINGERPRINTS.items():
        target = base / name
        require(target.resolve() == target and target.is_file() and
                target.stat().st_size <= 8 * 1024**2, "counter_missing")
        with target.open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == expected,
                    "counter_table_mismatch")
    cfg = parse_object((base / "tokenizer.json").read_bytes())
    require(cfg.get("pre") == "qwen4" and cfg.get("ignore_merges") is True,
            "counter_table_mismatch")
    model = models.BPE.from_file(str(base / "vocab.json"), str(base / "merges.txt"),
                                 ignore_merges=True, cache_capacity=64)
    tokenizer = Tokenizer(model)
    require(tokenizer.get_vocab_size() == cfg["vocab_size"], "counter_table_mismatch")
    tokenizer.pre_tokenizer = pre.Sequence([
        pre.Split(Regex(cfg["pre_pattern"]), behavior="isolated"),
        pre.ByteLevel(add_prefix_space=False, use_regex=False)])
    tokenizer.decoder = decoders.ByteLevel()

    def count(text):
        ids = tokenizer.encode(text, add_special_tokens=False).ids
        require(tokenizer.decode(ids, skip_special_tokens=False) == text,
                "counter_roundtrip")
        return len(ids)
    return count


def counts(key, counter):
    rows, digest = read_text(key)
    measured = {name: counter(text) for name, text in rows.items()}
    return dict(sha256=digest, raw_bpe_tokens=measured, model_requests=0,
                chat_template=False, model_usage_measured=False)
