from pathlib import Path
from types import SimpleNamespace

import pytest

from s1_audit.compatibility import guard_empty_wait_requests


SOURCE = (Path(__file__).parent / "fixtures" / "upstream_wait_loop.txt").read_text()


class Engine:
    def __init__(self, finish_after):
        self.finish_after = finish_after
        self.calls = []

    def generate(self, prompt_token_ids, **kwargs):
        self.calls.append([list(p) for p in prompt_token_ids])
        if not prompt_token_ids:
            raise ValueError("please provide at least one prompt")
        round_number = len(self.calls)
        return [SimpleNamespace(outputs=[SimpleNamespace(
            token_ids=[round_number], text=str(round_number),
            finish_reason="length" if round_number >= self.finish_after.get(p[0], 99) else "stop",
        )]) for p in prompt_token_ids]


def execute(source, prompts, finish_after):
    engine = Engine(finish_after)
    namespace = {
        "self": SimpleNamespace(model=engine, batch_size="auto"),
        "thinking_n_ignore": 5, "requests_tmp": prompts,
        "sampling_params": None, "indices": list(range(len(prompts))),
        "outputs_thinking": [None] * len(prompts),
        "until_thinking_tok": [[999]], "thinking_n_ignore_str": "Wait",
        "thinking_n_ignore_str_tok": [1000],
    }
    exec(compile(source, "pinned-upstream-wait-loop", "exec"), namespace)
    outputs = [(r.outputs[0].text, r.outputs[0].token_ids, r.outputs[0].finish_reason)
               for r in namespace["outputs_thinking"]]
    return engine.calls, outputs


def test_original_pinned_loop_reproduces_failure_after_length_finish():
    with pytest.raises(ValueError, match="at least one prompt"):
        execute(SOURCE, [[101]], {101: 4})


def test_guard_keeps_finished_output_without_empty_engine_call():
    calls, outputs = execute(guard_empty_wait_requests(SOURCE), [[101]], {101: 4})
    assert len(calls) == 4
    assert outputs[0][2] == "length"
    assert outputs[0][0] == "1Wait2Wait3Wait4"


def test_guard_preserves_normal_wait_behavior_exactly():
    prompts = [[101], [202]]
    assert execute(SOURCE, prompts, {}) == execute(guard_empty_wait_requests(SOURCE), prompts, {})


def test_finished_request_does_not_stop_other_requests():
    calls, outputs = execute(guard_empty_wait_requests(SOURCE), [[101], [202]], {101: 1, 202: 3})
    assert [len(c) for c in calls] == [2, 1, 1]
    assert outputs[0] == ("1", [1], "length")
    assert outputs[1] == ("1Wait2Wait3", [1, 1000, 2, 1000, 3], "length")


def test_guard_rejects_an_unknown_source_layout():
    with pytest.raises(ValueError, match="exactly one"):
        guard_empty_wait_requests("pass\n")
