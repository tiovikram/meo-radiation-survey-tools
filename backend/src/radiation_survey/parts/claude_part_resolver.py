"""Tier-3 resolution of unknown parts via a local `claude -p` session.

DEMO-ONLY PATH -- documented tradeoffs, accepted for a local demonstration and
to be replaced before any deployment: it shells out to the Claude Code CLI with
permission checks disabled so the session can use web search to characterise an
arbitrary part number, then asks tier 2 for comparables using what came back.
The prompt constrains the session to read-only behaviour; that is an
instruction, not a sandbox.
"""

import json
import re
import subprocess

_TIMEOUT_SECONDS = 240
_JSON_BLOCK = re.compile(r"\{.*\}", re.S)

_PROMPT = """You are resolving an electronic part for a radiation-survivability lookup.

The user supplied: {query}

This may be a part number, a plain-text description ("the flash controller in a
Samsung 990 Pro", "a rad-tolerant 12-bit SAR ADC from TI"), or both. Use web
search to identify the specific device. You may READ anything you need, but you
must NOT create, modify, or delete any files or directories, and must not run
any command that writes. Your only output is a single JSON object, no markdown
fences, no commentary, with exactly these keys:

{{"part_number": "...", "manufacturer": "..." or null,
  "technology": one of "CMOS","Bipolar","BiCMOS","SOI","SiC","GaN","GaAs", or null,
  "function": short noun phrase like "Operational Amplifier" or null,
  "notes": one sentence on radiation heritage if known, else null}}

If you cannot identify the part, return the JSON with nulls. Output ONLY the JSON."""


class ClaudePartResolver:

    def resolve(self, query: str) -> dict:
        try:
            completed = subprocess.run(
                [
                    "claude", "-p",
                    _PROMPT.format(query=query),
                    "--dangerously-skip-permissions",
                ],
                capture_output=True,
                text=True,
                timeout=_TIMEOUT_SECONDS,
            )
        except FileNotFoundError:
            return {"error": "claude CLI not found on PATH"}
        except subprocess.TimeoutExpired:
            return {"error": f"claude session timed out after {_TIMEOUT_SECONDS}s"}
        match = _JSON_BLOCK.search(completed.stdout or "")
        if not match:
            return {"error": "no JSON in claude output",
                    "raw": (completed.stdout or completed.stderr)[-500:]}
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as error:
            return {"error": f"unparseable JSON from claude: {error}"}
