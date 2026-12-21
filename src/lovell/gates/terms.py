import re
import tomllib
from pathlib import Path

from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding

TERMS = "paper/terms.toml"
COMMON = frozenset(
    "AI ML NLP CV RL LLM GPT BERT CNN RNN LSTM GAN MLP GPU CPU TPU RAM GB MB TB"
    " API URL HTTP HTML PDF CSV JSON SQL ID IID SGD MSE RMSE MAE AUC ROC PCA SVM KL OCR"
    " ASCII CUDA IEEE ACM ISO US UK EU II III".split()
)
VERBATIM = re.compile(r"\\begin\{(verbatim\*?|lstlisting)\}.*?\\end\{\1\}", re.DOTALL)
VERB = re.compile(r"\\verb\*?([^\sa-zA-Z*]).*?\1")
COMMENT = re.compile(r"(?<!\\)%[^\n]*")
MATH_ENVIRONMENTS = "equation|align|gather|multline|eqnarray|displaymath|math"
MATH = re.compile(
    rf"\$\$.*?\$\$|(?<!\\)\$.*?(?<!\\)\$|\\\(.*?\\\)|\\\[.*?\\\]"
    rf"|\\begin\{{({MATH_ENVIRONMENTS})(\*?)\}}.*?\\end\{{\1\2\}}",
    re.DOTALL,
)
ARGUMENT = re.compile(
    r"\\(?:begin|end|label|ref|eqref|autoref|pageref|cref|Cref|nocite|cite[a-z]*"
    r"|parencite|textcite|autocite)\*?(?:\s*\[[^\]]*\])*\s*\{[^}]*\}"
)
ACRONYM = re.compile(r"(?<![\\\w-])([A-Z]{2,}\d*)s?(?![\w-])")
LONG_BEFORE = re.compile(r"[A-Za-z][\w-]*\s*\(\s*$")
CLOSE_AFTER = re.compile(r"^s?\s*\)")
LONG_AFTER = re.compile(r"^s?\s*\(\s*[A-Za-z][^()]*\)")


def blank(text: str, pattern: re.Pattern) -> str:
    return pattern.sub(lambda match: re.sub(r"[^\n]", " ", match.group(0)), text)


def prose(text: str) -> str:
    return blank(blank(blank(text, VERBATIM), VERB), COMMENT)


def line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def forbidden(path: str, text: str, terms: list[dict]) -> list[Finding]:
    findings = []
    for term in terms:
        for name in term.get("avoid", []):
            words = r"\s+".join(re.escape(part) for part in name.split())
            match = re.search(rf"(?<![\w-]){words}(?![\w-])", text, re.IGNORECASE)
            if match is not None:
                cause = f"'{name}' is a name to avoid for '{term['name']}'"
                fix = f"write '{term['name']}' instead"
                findings.append(Finding("terms", cause, fix, path, line_of(text, match.start())))
    return findings


def expanded(text: str, match: re.Match) -> bool:
    before = text[max(0, match.start() - 200) : match.start()]
    after = text[match.start() + len(match[1]) : match.end() + 200]
    return bool(
        (LONG_BEFORE.search(before) and CLOSE_AFTER.match(after)) or LONG_AFTER.match(after)
    )


def unexpanded(path: str, text: str, seen: set[str]) -> list[Finding]:
    plain = blank(blank(text, MATH), ARGUMENT)
    findings = []
    for match in ACRONYM.finditer(plain):
        acronym = match[1]
        if acronym in seen:
            continue
        seen.add(acronym)
        if not expanded(plain, match):
            cause = f"acronym '{acronym}' is not expanded at its first use"
            fix = f"write the long form at first use, as 'Long Form ({acronym})'"
            findings.append(Finding("terms", cause, fix, path, line_of(text, match.start())))
    return findings


def known_acronyms(data: dict) -> set[str]:
    names = {term["name"] for term in data.get("term", [])}
    return set(COMMON) | names | set(data.get("acronyms", []))


def check(files: dict[str, str], data: dict) -> list[Finding]:
    seen, findings = known_acronyms(data), []
    for path, text in files.items():
        text = prose(text)
        findings.extend(forbidden(path, text, data.get("term", [])))
        findings.extend(unexpanded(path, text, seen))
    return findings


def read_terms(paper: Path) -> dict:
    try:
        data = tomllib.loads((paper / "terms.toml").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError(str(error)) from error
    terms = data.get("term", [])
    acronyms = data.get("acronyms", [])
    if not isinstance(terms, list) or not all(
        isinstance(term, dict)
        and isinstance(term.get("name"), str)
        and isinstance(term.get("avoid", []), list)
        and all(isinstance(name, str) for name in term.get("avoid", []))
        for term in terms
    ):
        raise ValueError("every [[term]] needs a 'name' and a list 'avoid'")
    if not isinstance(acronyms, list) or not all(isinstance(item, str) for item in acronyms):
        raise ValueError("'acronyms' must be a list of strings")
    return data


def run(diff: Diff, config: Config) -> list[Finding]:
    paper = diff.root / "paper"
    if not config.terms or not paper.is_dir():
        return []
    try:
        data = read_terms(paper)
    except ValueError as error:
        cause = f"invalid terms file ({error})"
        fix = "write [[term]] tables with name, definition and avoid"
        return [Finding("terms", cause, fix, TERMS, 1)]
    findings, files = [], {}
    for file in sorted(paper.rglob("*.tex")):
        if not file.is_file():
            continue
        path = file.relative_to(diff.root).as_posix()
        try:
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            cause = "paper file is unreadable"
            findings.append(Finding("terms", cause, "restore readable UTF-8 text", path, 1))
            continue
        files[path] = text
    return findings + check(files, data)
