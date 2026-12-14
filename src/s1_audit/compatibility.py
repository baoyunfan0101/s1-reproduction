"""Narrow, recorded compatibility fixes for a pinned upstream adapter."""

import ast
import difflib
import hashlib
import inspect
import textwrap
from pathlib import Path


PINNED_ADAPTER_SHA256 = "97d563d253f010dff3928456cd5b4f0bf8e5b521088b034d8920ebe458fdde98"


def guard_empty_wait_requests(source):
    """Stop the Wait loop when every pending request has already finished."""
    tree = ast.parse(source)
    loops = [node for node in ast.walk(tree) if isinstance(node, ast.For)
             and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name)
             and node.iter.func.id == "range" and len(node.iter.args) == 1
             and isinstance(node.iter.args[0], ast.Name)
             and node.iter.args[0].id == "thinking_n_ignore"]
    if len(loops) != 1:
        raise ValueError("Expected exactly one pinned upstream Wait loop")
    first = loops[0].body[0]
    indent = " " * first.col_offset
    lines = source.splitlines(keepends=True)
    lines.insert(first.lineno - 1,
                 indent + "# All requests may finish at the token cap before the last Wait.\n"
                 + indent + "if not requests_tmp:\n" + indent + "    break\n")
    return "".join(lines)


def install_empty_wait_guard(adapter):
    """Patch only this process's method; leave the upstream source tree intact."""
    original = adapter._model_generate
    source_file = Path(inspect.getsourcefile(original))
    file_hash = hashlib.sha256(source_file.read_bytes()).hexdigest()
    if file_hash != PINNED_ADAPTER_SHA256:
        raise ValueError("Upstream adapter differs from the diagnosed pinned source")
    source = textwrap.dedent(inspect.getsource(original))
    patched = guard_empty_wait_requests(source)
    namespace = {}
    exec(compile(patched, str(source_file) + ":empty-request-guard", "exec"), original.__globals__, namespace)
    replacement = namespace[original.__name__]
    replacement.__module__ = original.__module__
    replacement.__qualname__ = original.__qualname__
    adapter._model_generate = replacement
    return {
        "adapter_sha256": file_hash,
        "original_method_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "patched_method_sha256": hashlib.sha256(patched.encode()).hexdigest(),
        "source_tree_modified": False,
        "patch": "".join(difflib.unified_diff(source.splitlines(True), patched.splitlines(True),
                                             fromfile="upstream/VLLM._model_generate",
                                             tofile="in-memory/VLLM._model_generate")),
    }
