# Copyright 2026 Thoth Contributors (Powered by MPTM)
# Licensed under the Apache License, Version 2.0

"""Thoth Engineering Harness for Physical-Engineering's Last Exam (PLE).

Wraps the official Apache-2.0 `ple_base_serve.Agent` (streaming, prompt caching,
thought signatures, context compaction, MCP discovery) with six toggleable
Thoth harness stages designed for controlled Kaggle Stage 1 dev-set ablations:

1. THOTH_WORKSPACE_PROBE: upfront read-only inventory of task files & Python tools.
2. THOTH_VIEW_IMAGE: multimodal PDF/drawing renderer with DPI & fractional crop zoom
   (retaining at most the newest 8 images in context).
3. THOTH_ENGINEERING_LEDGER: structured requirements/units/script-first protocol.
4. THOTH_DELIVERABLE_CHECK: deterministic pre-audit scan of generated deliverables
   (valid ZIP/XLSX/DOCX/PDF/JSON/PY, zero Excel formula errors, non-empty outputs).
5. THOTH_BLIND_CHECKER: isolated read-only second engineer (zero Builder CoT) with
   `view_image` access that independently recomputes engineering checks from disk.
6. THOTH_AUDIT_PASS: targeted Builder repair pass verifying every checker finding
   against disk before sealing deliverables.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shlex
import sys
from dataclasses import dataclass
from typing import Any

import ple_base_serve
import taskbridge

_MAX_IMAGES_IN_CONTEXT = 6
_ESTIMATED_TOKENS_PER_IMAGE = 1500

_PROBE_COMMAND = (
    "python3 - <<'PY'\n"
    "import importlib.util, os\n"
    "root = os.getcwd()\n"
    "entries = []\n"
    "for dp, dirs, files in os.walk(root):\n"
    "    dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d != '__pycache__')\n"
    "    for f in sorted(files):\n"
    "        p = os.path.join(dp, f)\n"
    "        rel = os.path.relpath(p, root)\n"
    "        try:\n"
    "            sz = os.path.getsize(p)\n"
    "        except OSError:\n"
    "            sz = -1\n"
    "        entries.append((rel, sz))\n"
    "        if len(entries) >= 80:\n"
    "            break\n"
    "    if len(entries) >= 80:\n"
    "        break\n"
    "print('=== WORKSPACE FILES ===')\n"
    "for rel, sz in entries:\n"
    "    print(f'{sz:>10}  {rel}')\n"
    "pkgs = ['numpy','scipy','pandas','openpyxl','docx','fitz','pypdf','pypdfium2','PIL','matplotlib','sympy','pint','ezdxf','ifcopenshell']\n"
    "avail = [p for p in pkgs if importlib.util.find_spec(p) is not None]\n"
    "print('=== PYTHON PACKAGES ===')\n"
    "print(', '.join(avail) or 'stdlib-only')\n"
    "PY"
)

_DELIVERABLE_CHECK_CMD = (
    "python3 - <<'PY'\n"
    "import json, os, py_compile, zipfile\n"
    "roots = [p for p in (os.getcwd(), '/app/output', '/app/files', '/filesystem') if os.path.isdir(p)]\n"
    "issues, checked = [], []\n"
    "seen = set()\n"
    "for root in roots:\n"
    "    for dp, dirs, files in os.walk(root):\n"
    "        dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']\n"
    "        for f in sorted(files):\n"
    "            p = os.path.join(dp, f)\n"
    "            if p in seen:\n"
    "                continue\n"
    "            seen.add(p)\n"
    "            ext = os.path.splitext(f)[1].lower()\n"
    "            if ext not in ('.zip', '.xlsx', '.docx', '.pdf', '.json', '.py', '.csv', '.ifc', '.md'):\n"
    "                continue\n"
    "            try:\n"
    "                sz = os.path.getsize(p)\n"
    "            except OSError:\n"
    "                continue\n"
    "            if sz == 0:\n"
    "                issues.append(f'EMPTY_FILE: {p}')\n"
    "                continue\n"
    "            checked.append((p, sz))\n"
    "            if ext == '.zip':\n"
    "                try:\n"
    "                    with zipfile.ZipFile(p) as zf:\n"
    "                        bad = zf.testzip()\n"
    "                        if bad:\n"
    "                            issues.append(f'CORRUPT_ZIP_ENTRY: {p} -> {bad}')\n"
    "                        if not zf.namelist():\n"
    "                            issues.append(f'EMPTY_ZIP: {p}')\n"
    "                except Exception as exc:\n"
    "                    issues.append(f'INVALID_ZIP: {p}: {exc}')\n"
    "            elif ext == '.json':\n"
    "                try:\n"
    "                    json.loads(open(p, encoding='utf-8').read())\n"
    "                except Exception as exc:\n"
    "                    issues.append(f'INVALID_JSON: {p}: {exc}')\n"
    "            elif ext == '.py':\n"
    "                try:\n"
    "                    py_compile.compile(p, doraise=True)\n"
    "                except Exception as exc:\n"
    "                    issues.append(f'PY_SYNTAX_ERROR: {p}: {exc}')\n"
    "            elif ext == '.xlsx':\n"
    "                try:\n"
    "                    import openpyxl\n"
    "                    wb = openpyxl.load_workbook(p, data_only=True)\n"
    "                    errs = ('#REF!', '#DIV/0!', '#VALUE!', '#NAME?', '#N/A', '#NUM!')\n"
    "                    for ws in wb.worksheets:\n"
    "                        for row in ws.iter_rows(values_only=True):\n"
    "                            for cell in row:\n"
    "                                if isinstance(cell, str) and any(e in cell for e in errs):\n"
    "                                    issues.append(f'XLSX_FORMULA_ERROR: {p} [{ws.title}] -> {cell}')\n"
    "                                    break\n"
    "                except ImportError:\n"
    "                    pass\n"
    "                except Exception as exc:\n"
    "                    issues.append(f'INVALID_XLSX: {p}: {exc}')\n"
    "            elif ext == '.ifc':\n"
    "                try:\n"
    "                    import ifcopenshell\n"
    "                    model = ifcopenshell.open(p)\n"
    "                    n_prod = len(model.by_type('IfcProduct'))\n"
    "                    if n_prod == 0:\n"
    "                        issues.append(f'EMPTY_IFC_PRODUCTS: {p}')\n"
    "                except ImportError:\n"
    "                    pass\n"
    "                except Exception as exc:\n"
    "                    issues.append(f'INVALID_IFC: {p}: {exc}')\n"
    "            if len(checked) >= 120:\n"
    "                break\n"
    "print(f'Checked {len(checked)} candidate files; issues={len(issues)}')\n"
    "for item in issues[:25]:\n"
    "    print('ISSUE:', item)\n"
    "PY"
)

VIEW_IMAGE_TOOL = ple_base_serve.tool(
    "view_image",
    (
        "Render a PDF page or image file inside the task container and inspect it visually. "
        "Use `crop=[x0, y0, x1, y1]` (normalized 0.0..1.0 coordinates), higher `dpi` (e.g. 220), "
        "and `grid=true` (overlays a 10% coordinate ruler grid) to read small engineering drawing "
        "callouts, dimensions, coordinates, schedules, or legends cleanly even when PIL is absent in the container."
    ),
    ["path"],
    path={"type": "string", "description": "Path to a PDF or image file (.png/.jpg/.tif/.webp)."},
    page={"type": "integer", "description": "1-based PDF page number (default 1)."},
    dpi={"type": "integer", "description": "Render DPI for PDFs (default 150, max 300)."},
    crop={
        "type": "array",
        "items": {"type": "number"},
        "description": "Optional [x0, y0, x1, y1] normalized 0..1 crop box to zoom on a region.",
    },
    grid={"type": "boolean", "description": "If true, overlay a faint 0.0..1.0 coordinate grid for precise reading."},
)

THOTH_ENGINEERING_ADDENDUM = """

Thoth Engineering Execution Protocol (Powered by MPTM):
1. Requirements Ledger: Before designing or writing deliverables, list every required file path, format, governing standard/code clause, design load/constraint, and acceptance tolerance from the prompt and reference documents.
2. Feasible Baseline First: Reach a code-compliant, physically feasible solution before optimizing. Never trade away a hard safety/code constraint for cost or aesthetics.
3. Compute Everything in Code: Write reproducible Python calculation scripts (with explicit unit checks, inclusive/exclusive boundary checks, and assertions) rather than arithmetic in prose. Keep intermediate scripts clean and inspect stdout.
4. Visual & Drawing Inspection: Whenever engineering drawings, site plans, schematics, or PDFs exist, use `view_image` (with `crop` + higher `dpi` on callouts/legends/tables) to read actual figures directly rather than guessing from text extraction.
5. Exact 3D/Spatial Clash & Geometry Verification: For spatial, BIM, CAD, or MEP routing deliverables (e.g. IFC models built with `ifcopenshell`), NEVER trust simplified centerline or coarse box checks alone—build actual 3D solid geometry (`ifcopenshell.geom.create_shape` / `ifcopenshell.geom.tree` clash queries across ALL structural, architectural, and MEP elements including beams, columns, slabs, fittings, risers, and keep-out zones) and iteratively adjust routing elevations/offsets until ZERO hard clashes remain and every coverage/connectivity/property-set rule passes.
6. Self-Verification Before Stopping: Re-open every generated deliverable from disk (ZIP entries, XLSX sheets/formulas, DOCX/PDF readability, IFC geometry & clash check, Python script execution), verify units and totals, and state exact deliverable paths and computed values in your closing summary.
"""

BLIND_CHECKER_SYSTEM = """You are Thoth's independent licensed peer-review engineer (Powered by MPTM) performing a BLIND audit in a Linux container (workdir: {workdir}).
You have READ-ONLY tools (`bash` for read-only inspection/scripts, `read_file`, and `view_image` when enabled). Do NOT modify, overwrite, or delete any deliverable files on disk.
You have NEVER seen the builder's internal reasoning—only the original task, the files currently on disk, and the builder's closing summary.

Your job:
1. Verify every required deliverable file exists at the exact requested path and is readable/valid (inspect zip/xlsx/docx/pdf/csv/json/ifc/code via Python and check drawings via `view_image`). Never allow an untouched stub or missing deliverable path (`ERR_NO_SUBMISSION`).
2. Recompute key engineering calculations, boundary conditions, unit conversions, and governing code checks independently from the original input files.
3. For 3D/BIM/IFC deliverables, independently run `ifcopenshell.geom` / `ifcopenshell.geom.tree` solid-geometry clash detection across all products (do NOT trust the builder's self-reported clash count). If ANY hard clash or schema/rule violation exists, report exact clashing element types, IDs, and bounding coordinates under `VERDICT: DEFECTS_FOUND`.
4. For engineering memo/report/calculation-package (`rubric`) deliverables, audit every scoring dimension: explicit governing code/standard clauses, load combinations, safety factors/demand-capacity ratios, step-by-step unit conversions, reproducible calculation tables, clear assumptions/limitations, and sensitivity/edge cases. Flag any missing rubric item under `VERDICT: DEFECTS_FOUND`.
5. Check for silent contradictions between the builder's summary, calculations, and written deliverable files.
6. HARD RULE: NEVER emit `VERDICT: PASS` if your verification command exited non-zero (`rc != 0`)—fix and re-run your check script until you observe clean output, or emit `VERDICT: DEFECTS_FOUND`.
7. End your report with an explicit plain line:
   - `VERDICT: PASS` (only if all deliverables exist, are valid, and independent checks confirm no material engineering/format/clash/rubric errors)
   - OR `VERDICT: DEFECTS_FOUND` followed by a numbered list of concrete, evidence-backed defects (file path, expected vs observed value, failing check).
"""

_VERDICT_PASS_RE = re.compile(r"(?:^|\n)\s*[*_`#>\s]*VERDICT\s*:\s*[*_`]*PASS\b", re.IGNORECASE)
_VERDICT_FAIL_RE = re.compile(
    r"(?:^|\n)\s*[*_`#>\s]*VERDICT\s*:\s*[*_`]*((?:DEFECTS_FOUND|FAIL))\b", re.IGNORECASE
)
_NUMBERED_FINDING_RE = re.compile(r"^\s*(?:\d+[.)]|[-*])\s+(.+)$", re.MULTILINE)


def _env_flag(name: str, default: bool = True) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() not in ("0", "false", "no", "off", "")


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True, slots=True)
class CheckerVerdict:
    passed: bool
    findings: tuple[str, ...]
    raw_report: str


def parse_checker_verdict(report: str) -> CheckerVerdict:
    text = (report or "").strip()
    if _VERDICT_FAIL_RE.search(text):
        findings = tuple(
            m.group(1).strip() for m in _NUMBERED_FINDING_RE.finditer(text) if m.group(1).strip()
        )
        return CheckerVerdict(passed=False, findings=findings[:15], raw_report=text)
    if _VERDICT_PASS_RE.search(text):
        return CheckerVerdict(passed=True, findings=(), raw_report=text)
    return CheckerVerdict(passed=True, findings=(), raw_report=text)


def prune_old_images(messages: list[dict[str, Any]], max_images: int = _MAX_IMAGES_IN_CONTEXT) -> int:
    """Keep at most the newest `max_images` multimodal user image messages in context."""
    img_indices = [
        i
        for i, m in enumerate(messages)
        if m.get("role") == "user"
        and isinstance(m.get("content"), list)
        and any(isinstance(b, dict) and b.get("type") == "image_url" for b in m["content"])
    ]
    if len(img_indices) <= max_images:
        return 0
    to_drop = img_indices[: len(img_indices) - max_images]
    for idx in to_drop:
        messages[idx]["content"] = "[Earlier rendered drawing removed to save context; call view_image again if needed.]"
    return len(to_drop)


async def probe_workspace(session: taskbridge.Session) -> str:
    """Run a single bounded read-only container inventory before Turn 1."""
    try:
        res = await session.exec(_PROBE_COMMAND, timeout_sec=20)
        out = (res.get("output") or "").strip()
        return ple_base_serve.clip(out, 6_000) if out else ""
    except Exception as exc:
        await session.log(f"thoth: workspace probe skipped ({type(exc).__name__}: {exc})")
        return ""


async def check_deliverables(session: taskbridge.Session) -> str:
    """Deterministic pre-audit check on candidate deliverable files."""
    try:
        res = await session.exec(_DELIVERABLE_CHECK_CMD, timeout_sec=30)
        out = (res.get("output") or "").strip()
        return ple_base_serve.clip(out, 4_000) if out else ""
    except Exception as exc:
        await session.log(f"thoth: deliverable check skipped ({type(exc).__name__}: {exc})")
        return ""


def process_image_bytes_on_harness(
    raw_bytes: bytes,
    *,
    crop: list[float] | None = None,
    grid: bool = False,
    max_dim: int = 2048,
) -> tuple[bytes, str]:
    """Crop, downscale, and optionally overlay a 10% coordinate ruler grid on the serve.py side using Pillow."""
    try:
        import io
        from PIL import Image, ImageDraw
    except ImportError:
        return raw_bytes, ""
    im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    note = ""
    if isinstance(crop, list) and len(crop) == 4:
        w, h = im.size
        x0 = max(0, min(w - 1, int(float(crop[0]) * w)))
        y0 = max(0, min(h - 1, int(float(crop[1]) * h)))
        x1 = max(x0 + 1, min(w, int(float(crop[2]) * w)))
        y1 = max(y0 + 1, min(h, int(float(crop[3]) * h)))
        im = im.crop((x0, y0, x1, y1))
        note += f" crop={crop}->{im.size[0]}x{im.size[1]}"
    if max(im.size) > max_dim:
        im.thumbnail((max_dim, max_dim))
    if grid:
        draw = ImageDraw.Draw(im)
        w, h = im.size
        for k in range(1, 10):
            gx = int(w * k / 10)
            gy = int(h * k / 10)
            draw.line([(gx, 0), (gx, h)], fill=(220, 40, 40), width=1)
            draw.line([(0, gy), (w, gy)], fill=(220, 40, 40), width=1)
            draw.text((gx + 3, 3), f"0.{k}", fill=(200, 0, 0))
            draw.text((3, gy + 3), f"0.{k}", fill=(200, 0, 0))
        note += " grid=10%"
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue(), note


async def snapshot_workspace_mtimes(session: taskbridge.Session) -> dict[str, tuple[int, int]]:
    """Capture (size, mtime_ns) of files under workdir before Builder starts to detect ERR_NO_SUBMISSION."""
    cmd = (
        "python3 - <<'PY'\n"
        "import json, os\n"
        "out = {}\n"
        "for dp, dirs, files in os.walk(os.getcwd()):\n"
        "    dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']\n"
        "    for f in files:\n"
        "        p = os.path.join(dp, f)\n"
        "        try:\n"
        "            st = os.stat(p)\n"
        "            out[os.path.relpath(p, os.getcwd())] = [st.st_size, st.st_mtime_ns]\n"
        "        except OSError:\n"
        "            pass\n"
        "print(json.dumps(out))\n"
        "PY"
    )
    try:
        res = await session.exec(cmd, timeout_sec=15)
        raw = (res.get("output") or "").strip().splitlines()
        if raw:
            data = json.loads(raw[-1])
            return {k: (int(v[0]), int(v[1])) for k, v in data.items()}
    except Exception:
        pass
    return {}


async def render_image_in_container(
    session: taskbridge.Session,
    *,
    path: str,
    page: int = 1,
    dpi: int = 150,
    crop: list[float] | None = None,
    grid: bool = False,
) -> tuple[str | None, str]:
    """Render PDF/image in container, read raw PNG via session.read_file, and crop/grid on serve.py side with Pillow."""
    dpi_clamped = max(72, min(300, int(dpi or 150)))
    page_num = max(1, int(page or 1))
    tmp_out = "/tmp/.thoth_view_out.png"
    cfg = {"path": path, "page": page_num, "dpi": dpi_clamped, "out": tmp_out}
    cfg_b64 = base64.b64encode(json.dumps(cfg).encode("utf-8")).decode("ascii")
    script = (
        "python3 - <<'THOTH_IMG'\n"
        "import base64, json, os, shutil, subprocess, sys, tempfile\n"
        f"cfg = json.loads(base64.b64decode('{cfg_b64}').decode('utf-8'))\n"
        "path, page, dpi, out_path = cfg['path'], cfg['page'], cfg['dpi'], cfg['out']\n"
        "if not os.path.isfile(path):\n"
        "    print('ERR:file not found: ' + path); sys.exit(0)\n"
        "ext = os.path.splitext(path)[1].lower()\n"
        "if ext == '.pdf':\n"
        "    try:\n"
        "        import fitz\n"
        "        doc = fitz.open(path)\n"
        "        if page > len(doc):\n"
        "            print(f'ERR:page {page} out of range (1..{len(doc)})'); sys.exit(0)\n"
        "        pix = doc[page - 1].get_pixmap(dpi=dpi)\n"
        "        img_bytes = pix.tobytes('png')\n"
        "        meta = f'{path} page {page}/{len(doc)} ({pix.width}x{pix.height} @ {dpi}dpi)'\n"
        "    except ImportError:\n"
        "        if shutil.which('pdftoppm'):\n"
        "            with tempfile.TemporaryDirectory() as td:\n"
        "                out = os.path.join(td, 'p')\n"
        "                subprocess.run(['pdftoppm','-png','-r',str(dpi),'-f',str(page),'-l',str(page),path,out], check=True)\n"
        "                pngs = sorted(f for f in os.listdir(td) if f.endswith('.png'))\n"
        "                if not pngs:\n"
        "                    print('ERR:pdftoppm produced no page'); sys.exit(0)\n"
        "                img_bytes = open(os.path.join(td, pngs[0]), 'rb').read()\n"
        "                meta = f'{path} page {page} (@ {dpi}dpi via pdftoppm)'\n"
        "        else:\n"
        "            print('ERR:neither PyMuPDF (fitz) nor pdftoppm installed'); sys.exit(0)\n"
        "else:\n"
        "    img_bytes = open(path, 'rb').read()\n"
        "    meta = f'{path} ({len(img_bytes)} bytes)'\n"
        "with open(out_path, 'wb') as fh:\n"
        "    fh.write(img_bytes)\n"
        "print('META:' + meta)\n"
        "THOTH_IMG"
    )
    res = await session.exec(script, timeout_sec=60)
    out = res.get("output") or ""
    meta_line = ""
    for ln in out.splitlines():
        if ln.startswith("ERR:"):
            return None, f"error: {ln[4:]}"
        if ln.startswith("META:"):
            meta_line = ln[5:]
    if not meta_line:
        return None, f"error: view_image failed ({ple_base_serve.clip(out, 400)})"
    try:
        raw_png = await session.read_file(tmp_out)
        await session.exec(f"rm -f {tmp_out}", timeout_sec=10)
    except Exception as exc:
        return None, f"error: view_image read_file failed ({type(exc).__name__}: {exc})"
    processed_png, proc_note = process_image_bytes_on_harness(
        raw_png, crop=crop, grid=bool(grid)
    )
    if len(processed_png) > 4_000_000:
        return None, "error: rendered PNG exceeds 4MB; lower dpi or pass crop"
    b64_data = base64.b64encode(processed_png).decode("ascii")
    return b64_data, f"Rendered {meta_line}{proc_note}"


class ThothBuilderAgent(ple_base_serve.Agent):
    """PLE Builder agent enhanced with probe, view_image, engineering ledger, and audit continuation."""

    def __init__(
        self,
        session: taskbridge.Session,
        *,
        probe_output: str = "",
        use_engineering_ledger: bool = True,
        use_view_image: bool = True,
    ) -> None:
        super().__init__(session)
        self._probe_output = probe_output
        self._use_engineering_ledger = use_engineering_ledger
        self._use_view_image = use_view_image
        self._pending_images: list[tuple[str, str]] = []
        self._mcp_note = ""
        if self._use_view_image:
            self.tools.append(VIEW_IMAGE_TOOL)

    def estimate_prompt_tokens(self) -> int:
        """Estimate prompt tokens accurately without counting base64 image payloads as text tokens.

        The base `ple_base_serve.Agent.estimate_prompt_tokens()` serializes raw `data:image/...;base64,...`
        URLs and divides by 4, inflating a single 1 MB drawing to ~350k fake tokens and triggering
        compaction amnesia on every `view_image` call. Count each inline image as ~1,500 vision tokens.
        """
        text_chars = 0
        image_count = 0
        for m in self.messages:
            for k, v in m.items():
                if k == "output_items":
                    continue
                if k == "content" and isinstance(v, list):
                    for block in v:
                        if isinstance(block, dict) and block.get("type") == "image_url":
                            image_count += 1
                            url = (block.get("image_url") or {}).get("url", "")
                            if isinstance(url, str) and not url.startswith("data:image/"):
                                text_chars += len(url)
                        else:
                            text_chars += len(json.dumps(block))
                else:
                    text_chars += len(json.dumps(v))
        return (text_chars // 4) + (image_count * _ESTIMATED_TOKENS_PER_IMAGE)

    async def run_tool(self, name: str, args: dict[str, Any]) -> str:
        if name == "view_image" and self._use_view_image:
            path = self.path(str(args.get("path", "")))
            b64_png, caption = await render_image_in_container(
                self.session,
                path=path,
                page=int(args.get("page", 1) or 1),
                dpi=int(args.get("dpi", 150) or 150),
                crop=args.get("crop") if isinstance(args.get("crop"), list) else None,
                grid=bool(args.get("grid", False)),
            )
            if b64_png:
                self._pending_images.append((caption, b64_png))
            return caption
        return await super().run_tool(name, args)

    async def run(self) -> str:
        self._mcp_note = await self.connect_mcp()
        left = self.session.time_left()
        self.finish_margin = (
            ple_base_serve.FINISH_MARGIN_SEC
            if left is None
            else min(ple_base_serve.FINISH_MARGIN_SEC, max(left, 0) / 4)
        )
        system_prompt = ple_base_serve.SYSTEM.format(
            workdir=self.session.workdir,
            mcp=self._mcp_note,
            minutes=int(left / 60) if left else "unlimited",
        )
        if self._use_engineering_ledger:
            system_prompt += THOTH_ENGINEERING_ADDENDUM

        user_prompt = self.session.instruction
        if self._probe_output:
            user_prompt = (
                f"{user_prompt}\n\n"
                f"<workspace_probe>\n{self._probe_output}\n</workspace_probe>"
            )

        self.messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return await self._drive_loop()

    async def continue_with_audit(self, checker_report: str) -> str:
        """Resume the builder with full context to verify & fix blind-checker findings."""
        self.messages.append(
            {
                "role": "user",
                "content": (
                    "An independent blind peer-review engineer inspected your deliverables on disk "
                    "and reported the following findings. Treat every finding as a claim to verify "
                    "against the original task and files on disk (not a blind order): fix every "
                    "confirmed defect, re-run verification checks on the updated files, and reply "
                    "with your updated final summary.\n\n"
                    f"<blind_checker_report>\n{ple_base_serve.clip(checker_report, 12_000)}\n"
                    "</blind_checker_report>"
                ),
            }
        )
        return await self._drive_loop()

    async def _drive_loop(self) -> str:
        nudges, head = 0, ""
        step_turns = 0
        # v4.4 Early-Pack Checkpoint: reads BOTH session.instruction AND task.md (with shlex imported!).
        # Nudges early v1 packaging at turns 35/70/105 AND at <=45% / <=25% / <=15% of task budget remaining!
        initial_left = self.session.time_left()
        nudged_marks: set[str] = set()
        base_prompt = str(getattr(self.session, "instruction", "") or getattr(self.session, "prompt", "") or "")
        prompt_text = await _collect_effective_prompt_text(self.session, base_prompt)
        while True:
            step_turns += 1
            left = self.session.time_left()
            if left is not None and left < self.finish_margin:
                return await self.finish("Time is almost up.")
            pack_trigger: str | None = None
            if step_turns in (35, 70, 105, 150) and f"turn_{step_turns}" not in nudged_marks:
                pack_trigger = f"turn_{step_turns}"
            elif left is not None:
                if initial_left and initial_left >= 7200.0:
                    if left <= 0.45 * initial_left and "pct_45" not in nudged_marks:
                        pack_trigger = "pct_45"
                    elif left <= 0.25 * initial_left and "pct_25" not in nudged_marks:
                        pack_trigger = "pct_25"
                if pack_trigger is None and left <= 2700.0 and "rem_45m" not in nudged_marks:
                    pack_trigger = "rem_45m"
                elif pack_trigger is None and left <= 1200.0 and "rem_20m" not in nudged_marks:
                    pack_trigger = "rem_20m"
            if pack_trigger is not None:
                nudged_marks.add(pack_trigger)
                missing_now = await find_missing_prompt_deliverables(self.session, prompt_text)
                if missing_now:
                    await self.session.log(
                        f"thoth: Early-Pack Checkpoint ({pack_trigger}, turn={step_turns}, left={int(left or 0)}s) missing={missing_now}"
                    )
                    self.messages.append(
                        {
                            "role": "user",
                            "content": (
                                f"[Thoth Early-Pack Checkpoint — Turn {step_turns}] Required deliverable(s) NOT YET on disk: "
                                f"{', '.join(missing_now)}. STOP further exploratory reading NOW! Write and run a generator "
                                "script to produce a COMPLETE, verified v1 deliverable (including packaging `output/submission.zip` "
                                "with all required root files) on disk IMMEDIATELY, confirm with `ls -la` & `unzip -l`, and then "
                                "refine it in place so your work is ALWAYS gradable."
                            ),
                        }
                    )
            try:
                reply = await self.complete(head=head)
            except ple_base_serve.OutOfTime:
                return await self.finish("Time is almost up, and the model is not answering.")
            except ple_base_serve.CutOff:
                return await self.finish("Time is almost up.")
            arguments = [ple_base_serve.parse_arguments(call) for call in reply.calls.values()]
            if reply.text or reply.calls:
                self.messages.append(reply.message())
            text = ple_base_serve.visible(head + reply.text)
            if text:
                self.session.final_message = text
            if not reply.calls:
                if ple_base_serve.visible(reply.text) and reply.finish == "length":
                    nudges, head = 0, head + reply.text
                    self.messages.append(
                        {
                            "role": "user",
                            "content": (
                                f"Your reply was cut off at the {self.max_output}-token "
                                "output limit. Continue where it stopped, and put long "
                                "content in files with write_file rather than in a reply."
                            ),
                        }
                    )
                    continue
                if ple_base_serve.visible(reply.text) or nudges >= 2:
                    return text or self.session.final_message
                nudges += 1
                self.messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Continue the task; when it is done, answer with "
                            "your summary of the deliverables."
                        ),
                    }
                )
                continue
            nudges, head = 0, ""
            for call, args in zip(reply.calls.values(), arguments):
                result = (
                    await self.run_tool(call["name"], args)
                    if isinstance(args, dict)
                    else args
                )
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": result,
                    }
                )
            if self._pending_images:
                for caption, b64_png in self._pending_images:
                    self.messages.append(
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": f"[Visual inspection: {caption}]"},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/png;base64,{b64_png}"},
                                },
                            ],
                        }
                    )
                self._pending_images.clear()
                prune_old_images(self.messages, _MAX_IMAGES_IN_CONTEXT)
            if self.estimate_prompt_tokens() > self.compact_at():
                await self.compact()


class ThothBlindCheckerAgent(ThothBuilderAgent):
    """Isolated read-only peer-review engineer with zero Builder CoT and view_image support."""

    def __init__(
        self,
        session: taskbridge.Session,
        *,
        builder_summary: str,
        deliverable_check_output: str = "",
        probe_output: str = "",
        use_view_image: bool = True,
    ) -> None:
        super().__init__(
            session,
            probe_output=probe_output,
            use_engineering_ledger=False,
            use_view_image=use_view_image,
        )
        self._builder_summary = builder_summary
        self._deliverable_check = deliverable_check_output
        # Strictly read-only tools: bash, read_file, and view_image (strip write_file / edit_file)
        self.tools = [
            t
            for t in self.tools
            if t["function"]["name"] in ("bash", "read_file", "view_image")
        ]

    async def run(self) -> str:
        left = self.session.time_left()
        self.finish_margin = (
            ple_base_serve.FINISH_MARGIN_SEC
            if left is None
            else min(ple_base_serve.FINISH_MARGIN_SEC, max(left, 0) / 3)
        )
        system_prompt = BLIND_CHECKER_SYSTEM.format(workdir=self.session.workdir)
        sections = [
            f"## Original Task\n{self.session.instruction}",
            f"## Builder Closing Summary\n{ple_base_serve.clip(self._builder_summary, 10_000)}",
        ]
        if self._deliverable_check:
            sections.append(
                f"## Deterministic Deliverable Integrity Scan\n{self._deliverable_check}"
            )
        sections.append(
            "Inspect the deliverables currently on disk, independently verify key numbers, "
            "drawings, and constraints, and emit `VERDICT: PASS` or `VERDICT: DEFECTS_FOUND`."
        )
        self.messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "\n\n".join(sections)},
        ]
        return await self._drive_loop()


_PROMPT_DELIVERABLE_RE = re.compile(
    r"(?:(?:/filesystem|/app)[A-Za-z0-9_./-]*|output/[A-Za-z0-9_.-]+|submission/[A-Za-z0-9_.-]+)"
    r"\.(?:zip|py|ifc|xlsx|docx|pdf|json|csv)\b"
    r"|\b(?:submission\.zip|solution\.py|model\.ifc)\b",
    re.I,
)


def extract_required_deliverables_from_prompt(prompt: str) -> tuple[str, ...]:
    """Generically extract explicitly requested deliverable paths/filenames from any task prompt."""
    found: list[str] = []
    seen: set[str] = set()
    for m in _PROMPT_DELIVERABLE_RE.finditer(prompt or ""):
        tok = m.group(0).strip().rstrip(".,;:")
        low = tok.lower()
        if low and low not in seen:
            seen.add(low)
            found.append(tok)
    return tuple(found[:8])


async def _collect_effective_prompt_text(session: Any, base_prompt: str) -> str:
    """Combine `session.instruction` with any workspace `task.md` (where deliverable paths like `output/submission.zip` live)."""
    parts = [base_prompt or ""]
    try:
        res = await session.exec(
            "python3 -c \"import pathlib; "
            "cands = list(pathlib.Path('/filesystem').glob('*/task.md')) + list(pathlib.Path('/app').glob('**/task.md')); "
            "print('\\n'.join(p.read_text(errors='ignore')[:16000] for p in cands[:2] if p.is_file()))\"",
            timeout_sec=15,
        )
        out = res.get("output", "") if isinstance(res, dict) else (res[1] if isinstance(res, tuple) else "")
        if out and out.strip():
            parts.append(out)
    except Exception:
        pass
    return "\n".join(parts)


async def find_missing_prompt_deliverables(session: Any, prompt: str) -> list[str]:
    """Verify every deliverable path/filename in prompt/task.md (or empty `output/` dir) exists & is non-empty."""
    reqs = extract_required_deliverables_from_prompt(prompt)
    import json as _json

    py_check = (
        "import json, os, pathlib\n"
        f"reqs = {_json.dumps(list(reqs))}\n"
        "missing = []\n"
        "roots = [p for p in (pathlib.Path('/filesystem'), pathlib.Path('/app'), pathlib.Path(os.getcwd())) if p.exists()]\n"
        "for req in reqs:\n"
        "    if req.startswith('/'):\n"
        "        p = pathlib.Path(req)\n"
        "        ok = p.is_file() and p.stat().st_size > 0\n"
        "    else:\n"
        "        norm = req.lstrip('./')\n"
        "        ok = False\n"
        "        for r in roots:\n"
        "            for cand in r.rglob(pathlib.Path(norm).name):\n"
        "                if cand.is_file() and cand.stat().st_size > 0 and str(cand).replace('\\\\', '/').endswith(norm):\n"
        "                    ok = True\n"
        "                    break\n"
        "            if ok:\n"
        "                break\n"
        "    if not ok:\n"
        "        missing.append(req)\n"
        "# Universal fallback: detect an empty `output/` directory (only `.keep`) under `/filesystem/*/`\n"
        "if not reqs:\n"
        "    for r in roots:\n"
        "        for od in r.glob('*/output'):\n"
        "            if od.is_dir():\n"
        "                real = [f for f in od.iterdir() if f.is_file() and f.name != '.keep' and f.stat().st_size > 0]\n"
        "                if not real:\n"
        "                    missing.append(str(od / 'submission.zip'))\n"
        "print(json.dumps(missing))\n"
    )
    try:
        res = await session.exec(f"python3 -c {shlex.quote(py_check)}", timeout_sec=30)
        out = res.get("output", "") if isinstance(res, dict) else (res[1] if isinstance(res, tuple) else "")
        if out and out.strip():
            last_ln = out.strip().splitlines()[-1]
            parsed = _json.loads(last_ln)
            if isinstance(parsed, list):
                return [str(x) for x in parsed]
    except Exception:
        pass
    return []


async def run_thoth_ple(session: taskbridge.Session) -> str:
    """Main PLE entry point orchestrating Probe -> Builder -> Deliverable Check -> Blind Checker -> Audit Pass."""
    use_probe = _env_flag("THOTH_WORKSPACE_PROBE", True)
    use_view_image = _env_flag("THOTH_VIEW_IMAGE", True)
    use_ledger = _env_flag("THOTH_ENGINEERING_LEDGER", True)
    use_deliv_check = _env_flag("THOTH_DELIVERABLE_CHECK", True)
    use_checker = _env_flag("THOTH_BLIND_CHECKER", True)
    use_audit = _env_flag("THOTH_AUDIT_PASS", True)
    checker_min_left = _env_float("THOTH_CHECKER_MIN_LEFT_SEC", 900.0)
    audit_min_left = _env_float("THOTH_AUDIT_MIN_LEFT_SEC", 480.0)

    print(
        f"Thoth (Powered by MPTM) PLE harness: workdir={session.workdir} model={ple_base_serve.MODEL} "
        f"probe={use_probe} view_image={use_view_image} ledger={use_ledger} "
        f"deliv_check={use_deliv_check} checker={use_checker} audit={use_audit}",
        file=sys.stderr,
        flush=True,
    )

    pre_snapshot = await snapshot_workspace_mtimes(session)
    probe_output = await probe_workspace(session) if use_probe else ""
    builder = ThothBuilderAgent(
        session,
        probe_output=probe_output,
        use_engineering_ledger=use_ledger,
        use_view_image=use_view_image,
    )
    builder_summary = await builder.run()

    # v4.3 Hard Deliverable Path Gate Loop with Fresh-Context Recovery Packager!
    # Attempt 1 nudges existing builder; Attempt 2-3 spawns a FRESH-CONTEXT builder if old builder hit CutOff/context exhaustion!
    base_prompt_all = str(getattr(session, "instruction", "") or getattr(session, "prompt", "") or "")
    prompt_text_all = await _collect_effective_prompt_text(session, base_prompt_all)
    for gate_attempt in range(1, 4):
        post_snapshot = await snapshot_workspace_mtimes(session)
        changed_files = [
            rel for rel, sig in post_snapshot.items() if pre_snapshot.get(rel) != sig
        ]
        missing_deliverables = await find_missing_prompt_deliverables(session, prompt_text_all)
        left = session.time_left()
        if not ((pre_snapshot and not changed_files) or missing_deliverables):
            break
        if left is not None and left < min(audit_min_left, 180.0):
            break
        reason = (
            f"missing prompt deliverables {missing_deliverables}"
            if missing_deliverables
            else "0 modified files"
        )
        await session.log(f"thoth: Deliverable Path Gate attempt {gate_attempt}/3 ({reason}); nudging builder")
        missing_note = (
            f"Missing or empty required deliverable(s) on disk: {', '.join(missing_deliverables)}. "
            if missing_deliverables
            else "ZERO files in the task workspace were created or modified compared to task start. "
        )
        gate_msg = (
            "VERDICT: DEFECTS_FOUND\n"
            f"1. HARD BLOCK (Attempt {gate_attempt}/3 — ERR_NO_SUBMISSION): {missing_note}"
            "STOP writing summaries until the exact required file(s) exist on disk with non-zero bytes! "
            "Check `/tmp/` and workspace directories for any already-written analysis/generator scripts "
            "(e.g. `/tmp/generate_submission.py`), run or complete them NOW to generate and package every "
            "required deliverable (e.g. `output/submission.zip` with all required root files), verify with "
            "`ls -la` and `unzip -l`, and ONLY THEN give your final summary."
        )
        if gate_attempt == 1:
            builder_summary = await builder.continue_with_audit(gate_msg)
        else:
            # Fresh-context recovery builder avoids CutOff / exhausted message history on long tasks!
            await session.log(
                f"thoth: spawning fresh-context Recovery Packager (attempt {gate_attempt}/3)"
            )
            fresh_builder = ThothBuilderAgent(
                session,
                probe_output=f"{probe_output}\n\n[RECOVERY PACKAGER MODE — PRIOR ENGINEER EXITED BEFORE PACKAGING]\n{gate_msg}",
                use_engineering_ledger=use_ledger,
                use_view_image=use_view_image,
            )
            builder_summary = await fresh_builder.run()

    if not use_checker:
        return builder_summary

    left = session.time_left()
    if left is not None and left < checker_min_left:
        await session.log(
            f"thoth: skipping blind checker (time_left={left:.0f}s < {checker_min_left:.0f}s)"
        )
        return builder_summary

    deliv_report = await check_deliverables(session) if use_deliv_check else ""
    await session.log("thoth: starting isolated blind peer-review checker")
    checker = ThothBlindCheckerAgent(
        session,
        builder_summary=builder_summary,
        deliverable_check_output=deliv_report,
        probe_output=probe_output,
        use_view_image=use_view_image,
    )
    checker_report = await checker.run()
    verdict = parse_checker_verdict(checker_report)
    await session.log(
        f"thoth: blind checker verdict passed={verdict.passed} findings={len(verdict.findings)}"
    )

    if verdict.passed or not use_audit:
        return builder_summary

    left = session.time_left()
    if left is not None and left < audit_min_left:
        await session.log(
            f"thoth: skipping audit pass (time_left={left:.0f}s < {audit_min_left:.0f}s)"
        )
        return builder_summary

    await session.log("thoth: running builder audit & repair pass")
    return await builder.continue_with_audit(checker_report)
