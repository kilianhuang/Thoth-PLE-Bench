"""Unit tests for Thoth PLE-Bench harness (verdict parsing, time guardrails, audit cascade)."""

from __future__ import annotations

import pytest

from thoth_ple import harness


def test_parse_checker_verdict_pass_and_fail() -> None:
    v_pass = harness.parse_checker_verdict(
        "All files verified on disk.\nVERDICT: PASS\n"
    )
    assert v_pass.passed is True
    assert v_pass.findings == ()

    v_fail = harness.parse_checker_verdict(
        "VERDICT: DEFECTS_FOUND\n"
        "1. Missing load combination 1.2D+1.6L in calc.xlsx\n"
        "2. Beam section W14x22 fails deflection check L/360\n"
    )
    assert v_fail.passed is False
    assert len(v_fail.findings) == 2
    assert "calc.xlsx" in v_fail.findings[0]


@pytest.mark.asyncio
async def test_run_thoth_ple_triggers_blind_checker_and_audit(monkeypatch: pytest.MonkeyPatch) -> None:
    events: list[str] = []

    class FakeSession:
        workdir = "/app"
        instruction = "Design a steel beam and write /app/report.md."
        limits = {"agent_timeout_sec": 3600}
        mcp_servers: list[dict[str, object]] = []
        final_message = ""

        def time_left(self) -> float:
            return 2500.0

        async def exec(self, command: str, timeout_sec: int = 120) -> dict[str, object]:
            events.append("probe")
            return {"exit_code": 0, "output": "=== WORKSPACE FILES ===\n  1024  spec.pdf"}

        async def log(self, msg: str) -> None:
            events.append(f"log:{msg}")

    class FakeBuilder:
        def __init__(self, session, *, probe_output="", use_engineering_ledger=True, use_view_image=True) -> None:
            assert "spec.pdf" in probe_output
            assert use_engineering_ledger is True
            assert use_view_image is True

        async def run(self) -> str:
            events.append("builder_run")
            return "Initial summary: wrote /app/report.md"

        async def continue_with_audit(self, checker_report: str) -> str:
            events.append("builder_audit")
            assert "unit error" in checker_report
            return "Fixed summary: verified /app/report.md"

    class FakeChecker:
        def __init__(self, session, *, builder_summary, deliverable_check_output="", probe_output="", use_view_image=True) -> None:
            assert "Initial summary" in builder_summary

        async def run(self) -> str:
            events.append("checker_run")
            return "VERDICT: DEFECTS_FOUND\n1. unit error in kN vs kip"

    monkeypatch.setattr(harness, "ThothBuilderAgent", FakeBuilder)
    monkeypatch.setattr(harness, "ThothBlindCheckerAgent", FakeChecker)

    out = await harness.run_thoth_ple(FakeSession())  # type: ignore[arg-type]
    assert out == "Fixed summary: verified /app/report.md"
    assert "builder_run" in events and "checker_run" in events and "builder_audit" in events


def test_prune_old_images_keeps_newest_limit() -> None:
    msgs = [{"role": "system", "content": "sys"}]
    for i in range(11):
        msgs.append(
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"img {i}"},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,AAA{i}"}},
                ],
            }
        )
    dropped = harness.prune_old_images(msgs, max_images=8)
    assert dropped == 3
    remaining_images = [
        m for m in msgs if isinstance(m.get("content"), list)
    ]
    assert len(remaining_images) == 8


def test_harness_side_pillow_crop_and_grid_works() -> None:
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (400, 200), color=(255, 255, 255)).save(buf, format="PNG")
    out_bytes, note = harness.process_image_bytes_on_harness(
        buf.getvalue(), crop=[0.0, 0.0, 0.5, 0.5], grid=True
    )
    im = Image.open(io.BytesIO(out_bytes))
    assert im.size == (200, 100)
    assert "crop=" in note and "grid=10%" in note


@pytest.mark.asyncio
async def test_v3_deliverable_path_gate_nudges_on_zero_changes(monkeypatch: pytest.MonkeyPatch) -> None:
    nudges: list[str] = []

    class FakeSession:
        workdir = "/app"
        instruction = "Create /app/output/report.pdf"
        final_message = ""

        def time_left(self) -> float:
            return 5000.0

        async def exec(self, command: str, timeout_sec: int = 120) -> dict:
            if "os.stat" in command:
                return {"output": '{"output/stub.py": [536, 1000]}'}
            return {"output": ""}

        async def log(self, msg: str) -> None:
            pass

    class FakeBuilder:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def run(self) -> str:
            return "Claimed done without writing files"

        async def continue_with_audit(self, report: str) -> str:
            nudges.append(report)
            return "Actually wrote /app/output/report.pdf"

    monkeypatch.setenv("THOTH_BLIND_CHECKER", "0")
    monkeypatch.setattr(harness, "ThothBuilderAgent", FakeBuilder)
    out = await harness.run_thoth_ple(FakeSession())  # type: ignore[arg-type]
    assert out == "Claimed done without writing files"
    assert len(nudges) == 1 and "ERR_NO_SUBMISSION" in nudges[0]


@pytest.mark.asyncio
async def test_run_thoth_ple_skips_checker_near_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    events: list[str] = []

    class TightSession:
        workdir = "/app"
        instruction = "Quick check"
        limits = {"agent_timeout_sec": 600}
        mcp_servers: list[dict[str, object]] = []
        final_message = ""

        def time_left(self) -> float:
            return 300.0

        async def exec(self, command: str, timeout_sec: int = 120) -> dict[str, object]:
            return {"exit_code": 0, "output": ""}

        async def log(self, msg: str) -> None:
            events.append(msg)

    class FakeBuilder:
        def __init__(self, session, **kwargs) -> None:
            pass

        async def run(self) -> str:
            events.append("builder_only")
            return "Done"

    monkeypatch.setattr(harness, "ThothBuilderAgent", FakeBuilder)
    out = await harness.run_thoth_ple(TightSession())  # type: ignore[arg-type]
    assert out == "Done"
    assert any("skipping blind checker" in e for e in events)


def test_v44_estimate_prompt_tokens_does_not_inflate_base64_images() -> None:
    """Regression test: 1MB base64 PNGs must NOT trigger fake 350k-token compaction amnesia."""

    class DummySession:
        workdir = "/app"
        instruction = "Inspect drawings"
        limits = {"agent_timeout_sec": 3600}
        mcp_servers: list[dict[str, object]] = []
        final_message = ""

        def time_left(self) -> float:
            return 3600.0

    agent = harness.ThothBuilderAgent(DummySession())  # type: ignore[arg-type]
    fake_b64 = "A" * 1_400_000  # ~1 MB PNG base64
    agent.messages = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "Inspect drawing"},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "[Visual inspection: E-001.png]"},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{fake_b64}"}},
            ],
        },
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "[Visual inspection: E-201.png]"},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{fake_b64}"}},
            ],
        },
    ]
    est = agent.estimate_prompt_tokens()
    # Two 1MB images should be ~3,000 vision tokens + tiny text, NOT 700,000+ fake tokens!
    assert 3000 <= est < 10_000


@pytest.mark.asyncio
async def test_v44_find_missing_prompt_deliverables_works_with_shlex() -> None:
    """Regression test: shlex must be imported so find_missing_prompt_deliverables runs real python check."""
    seen: list[str] = []

    class FakeSession:
        async def exec(self, command: str, timeout_sec: int = 30) -> dict[str, str]:
            seen.append(command)
            return {"output": '["/filesystem/task17/output/submission.zip"]'}

    missing = await harness.find_missing_prompt_deliverables(
        FakeSession(), "write deliverable to /filesystem/task17/output/submission.zip"
    )
    assert missing == ["/filesystem/task17/output/submission.zip"]
    assert len(seen) == 1 and "python3 -c" in seen[0]
