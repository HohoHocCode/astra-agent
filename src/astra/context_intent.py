"""Small English and Vietnamese intent cues, independent of the file ranker."""
from dataclasses import dataclass
import re

from .repo_provider import question
from .task_analyzer import tokens

CUES = {
    "definition": r"define[ds]?|definition|locate|declare[ds]?|signature|định nghĩa|khai báo|nằm ở",
    "caller": r"callers?|who calls?|what calls?|calls?|invokes?|call site|gọi|chỗ gọi|sử dụng",
    "callee": r"callees?|calls? into|invoke[ds]? by|called by|được gọi|gọi tới",
    "dependency": r"depend\w*|imports?|flow|trace|delegat\w*|pass\w*|forward\w*|phụ thuộc|luồng|chuyển",
    "bug": r"bug|why|fail\w*|exception|error|raises?|wrong|invalid|missing|reject\w*|crash\w*|"
           r"unexpected|incorrect|không|tại sao|lỗi|sai|thất bại|ngoại lệ",
    "impact": r"impact\w*|changes?|affect\w*|break\w*|consequence|downstream|ảnh hưởng|thay đổi",
    "test": r"tests?|tested|assert\w*|regression|verify|verifies|pytest|coverage|kiểm thử|kiểm tra",
    "explain": r"how|explain|behavior|behaviour|when|giải thích|xử lý|hoạt động|khi nào",
}
PATTERNS = {k: re.compile(r"\b(?:" + p + r")\b", re.I) for k, p in CUES.items()}
WORD = re.compile(r"[^\W\d]\w*|_[\w]+")
LITERAL = re.compile(r"""[`'"]([^`'"\r\n]{2,96})[`'"]""")
GENERIC = frozenset("""the a an if so define definition locate file line caller why function class
which what who how when where called call into using helper need method code one are for from to and
or in with on can their this that does do must is được có nào khi một tìm cho của các và hàm lớp
gọi tại sao đúng có thể mã trong ở những nào thực hiện này không""".split())


@dataclass(frozen=True)
class Intent:
    kinds: frozenset[str]
    words: frozenset[str]
    identifiers: frozenset[str]
    exact: frozenset[str]
    quotes: tuple[str, ...]


def interpret(query):
    question(query)
    kinds = frozenset(k for k, rx in PATTERNS.items() if rx.search(query))
    quotes = tuple(dict.fromkeys(LITERAL.findall(query)))[:8]
    raw = [w for w in WORD.findall(query) if w.casefold() not in GENERIC]
    identifiers = frozenset(w.casefold() for w in raw if len(w) >= 2)
    exact = frozenset(w.casefold() for w in raw if "_" in w or
                      any(c.isupper() for c in w[1:]) or w in quotes)
    words = frozenset(tokens(query)) - GENERIC
    return Intent(kinds or frozenset({"general"}), words, identifiers, exact, quotes)
