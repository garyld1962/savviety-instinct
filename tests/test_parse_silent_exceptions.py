"""Swallowed-exception counts on ``FunctionDefNode`` in both languages.

Each case is written once per language so the two adapters are held to
the same rule: a handler counts when its body is empty, ``pass``, only
logging calls, or a return of an empty value, and it never counts toward
the Function that encloses the nested function holding it. Serves PZA-FR-7.
"""

from __future__ import annotations

import pytest

from savviety_instinct.parse.python import PYTHON_ADAPTER
from savviety_instinct.parse.types import FunctionDefNode, ParseResult
from savviety_instinct.parse.typescript import TYPESCRIPT_ADAPTER


def _parse(language: str, source: str) -> ParseResult:
    """Parse `source` with the adapter for `language` and require a clean parse."""
    adapter = PYTHON_ADAPTER if language == "python" else TYPESCRIPT_ADAPTER
    result = adapter.parse_source(source.encode(), f"<test>.{language}")
    assert result.ok, result.errors
    return result


def _function(result: ParseResult, name: str) -> FunctionDefNode:
    """Return the Function called `name`, failing the test when it is absent."""
    for fn in result.functions:
        if fn.name == name:
            return fn
    raise LookupError(name)


def _py(handler_body: str) -> str:
    """Wrap a Python handler body in a function ``f`` with one try/except."""
    return f"def f():\n    try:\n        work()\n    except ValueError as exc:\n{handler_body}\n"


def _ts(handler_body: str) -> str:
    """Wrap a TypeScript handler body in a function ``f`` with one try/catch."""
    return (
        f"function f() {{\n  try {{\n    work();\n  }} catch (exc) {{\n{handler_body}\n  }}\n}}\n"
    )


SILENT_CASES = [
    pytest.param("python", _py("        ..."), id="python-empty"),
    pytest.param("python", _py("        pass"), id="python-pass"),
    pytest.param("python", _py("        # ignored\n        pass"), id="python-pass-comment"),
    pytest.param("python", _py("        print(exc)"), id="python-print"),
    pytest.param("python", _py("        logger.warning('x', exc)"), id="python-logger"),
    pytest.param(
        "python", _py("        log.error(exc)\n        return None"), id="python-log-none"
    ),
    pytest.param("python", _py("        return None"), id="python-return-none"),
    pytest.param("python", _py("        return"), id="python-bare-return"),
    pytest.param("python", _py("        return {}"), id="python-return-dict"),
    pytest.param("python", _py("        return []"), id="python-return-list"),
    pytest.param("python", _py("        return False"), id="python-return-false"),
    pytest.param(
        "python",
        "def f():\n    try:\n        work()\n    except* ValueError:\n        pass\n",
        id="python-except-group",
    ),
    pytest.param("typescript", _ts(""), id="ts-empty"),
    pytest.param("typescript", _ts("    // ignored"), id="ts-comment-only"),
    pytest.param("typescript", _ts("    console.error(exc);"), id="ts-console"),
    pytest.param("typescript", _ts("    this.logger.warn('x', exc);"), id="ts-logger"),
    pytest.param("typescript", _ts("    return null;"), id="ts-return-null"),
    pytest.param("typescript", _ts("    return undefined;"), id="ts-return-undefined"),
    pytest.param("typescript", _ts("    return;"), id="ts-bare-return"),
    pytest.param("typescript", _ts("    return {};"), id="ts-return-object"),
    pytest.param("typescript", _ts("    return [];"), id="ts-return-array"),
    pytest.param("typescript", _ts("    console.log(exc);\n    return false;"), id="ts-log-false"),
]


@pytest.mark.parametrize(("language", "source"), SILENT_CASES)
def test_silent_handler_counts_one(language: str, source: str) -> None:
    """Each silent handler shape contributes exactly one to the count."""
    assert _function(_parse(language, source), "f").silent_exception_count == 1


LOUD_CASES = [
    pytest.param("python", _py("        raise"), id="python-reraise"),
    pytest.param("python", _py("        raise RuntimeError() from exc"), id="python-raise-new"),
    pytest.param("python", _py("        log.error(exc)\n        raise"), id="python-log-raise"),
    pytest.param("python", _py("        sys.exit(1)"), id="python-exit"),
    pytest.param("python", _py("        value = 0"), id="python-default"),
    pytest.param("python", _py("        errors.append(exc)"), id="python-record"),
    pytest.param("python", _py("        return 0"), id="python-return-value"),
    pytest.param("python", _py("        handle(exc)"), id="python-plain-call"),
    pytest.param("python", _py("        return [exc]"), id="python-return-filled-list"),
    pytest.param("python", _py("        return {'error': exc}"), id="python-return-filled-dict"),
    pytest.param("typescript", _ts("    throw exc;"), id="ts-rethrow"),
    pytest.param("typescript", _ts("    console.error(exc);\n    throw exc;"), id="ts-log-throw"),
    pytest.param("typescript", _ts("    process.exit(1);"), id="ts-exit"),
    pytest.param("typescript", _ts("    value = 0;"), id="ts-default"),
    pytest.param("typescript", _ts("    errors.push(exc);"), id="ts-record"),
    pytest.param("typescript", _ts("    return 0;"), id="ts-return-value"),
    pytest.param("typescript", _ts("    handle(exc);"), id="ts-plain-call"),
    pytest.param("typescript", _ts("    return [exc];"), id="ts-return-filled-array"),
    pytest.param("typescript", _ts("    return { error: exc };"), id="ts-return-filled-object"),
]


@pytest.mark.parametrize(("language", "source"), LOUD_CASES)
def test_handler_that_acts_counts_zero(language: str, source: str) -> None:
    """Handlers that re-raise, throw, exit, assign a default or record count 0.

    The plain-call and filled-collection cases pin the two edges of the
    silent rule: only a logging call is silent, not any call, and only an
    empty collection is an empty return, not any list, dict, array or object.
    """
    assert _function(_parse(language, source), "f").silent_exception_count == 0


@pytest.mark.parametrize(
    ("language", "source"),
    [
        pytest.param(
            "python",
            _py("        pass") + "    try:\n        more()\n    except OSError:\n        pass\n",
            id="python",
        ),
        pytest.param(
            "typescript",
            "function f() {\n  try { work(); } catch {}\n  try { more(); } catch (e) { return null; }\n}\n",
            id="typescript",
        ),
    ],
)
def test_each_silent_handler_adds_one(language: str, source: str) -> None:
    """Two silent handlers in one Function count two."""
    assert _function(_parse(language, source), "f").silent_exception_count == 2


NESTED_PY = """
def outer():
    def inner():
        try:
            work()
        except ValueError:
            pass
    return inner
"""

NESTED_TS = """
function outer() {
  function inner() {
    try { work(); } catch (e) {}
  }
  const cb = () => {
    try { work(); } catch (e) {}
  };
  return [inner, cb];
}
"""

HOISTED_PY = """
def inner():
    try:
        work()
    except ValueError:
        pass
"""

HOISTED_TS = """
function inner() {
  try { work(); } catch (e) {}
}
"""


@pytest.mark.parametrize(
    ("language", "nested", "hoisted"),
    [
        pytest.param("python", NESTED_PY, HOISTED_PY, id="python"),
        pytest.param("typescript", NESTED_TS, HOISTED_TS, id="typescript"),
    ],
)
def test_nested_function_handler_counts_toward_nested_function_only(
    language: str, nested: str, hoisted: str
) -> None:
    """A handler in a nested function adds nothing to the outer Function.

    Neither adapter emits a nested function as a Function of its own, so
    the nested side is checked by parsing the same function at module
    level, where it is a Function and its handler counts.
    """
    assert _function(_parse(language, nested), "outer").silent_exception_count == 0
    assert _function(_parse(language, hoisted), "inner").silent_exception_count == 1


@pytest.mark.parametrize(
    ("language", "source"),
    [
        pytest.param("python", "def f():\n    return work()\n", id="python"),
        pytest.param("typescript", "function f() {\n  return work();\n}\n", id="typescript"),
    ],
)
def test_function_without_handler_counts_zero(language: str, source: str) -> None:
    """A Function with no handler has a count of 0."""
    assert _function(_parse(language, source), "f").silent_exception_count == 0


CALLBACK_TS = """
function outer(items: number[]) {
  items.forEach((item) => {
    try { work(item); } catch (e) {}
  });
  run(function () {
    try { work(0); } catch (e) { console.error(e); }
  });
}
"""


def test_anonymous_callback_handler_counts_toward_enclosing_function() -> None:
    """A silent ``catch`` in an anonymous TypeScript callback counts for the encloser.

    An anonymous callback is no Function of its own, and its statements
    already count toward the enclosing Function, so its handler must too or
    it is counted nowhere. Serves PZA-FR-7.
    """
    result = _parse("typescript", CALLBACK_TS)
    assert [fn.name for fn in result.functions] == ["outer"]
    assert _function(result, "outer").silent_exception_count == 2
