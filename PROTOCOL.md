# Cerebro Build — protocol v2 ("max")

Version dated 2026-12-11. Goal: comparable results across frontier and local models.

## Task
- Identical prompt for every model: `prompt/PROMPT.md` (copied into each run folder).
- One attempt per model ("one-shot"). No retries, no follow-up turns, no human or agent edits.

## No tools
The model must answer with text only. It may not read, write, run, browse or search.
- Claude Fable: `claude -p --tools ""` (no built-in tools).
- GPT Astra: `codex exec` with `--disable shell_tool --disable unified_exec --disable browser_use --disable in_app_browser --disable sleep_tool -c web_search=disabled --sandbox read-only`.
- Gemini Carbon: `agy -p` in a run folder whose `.agents/hooks.json` denies every tool call (PreToolUse → deny). Any attempted tool call is denied and recorded.
- Local models: plain chat completion against the engine endpoint (no tools in the request).
The CLIs add their own system prompts; that is documented, not changed.

## Reasoning
Every model runs at the highest reasoning level it officially supports, verified on 2026-12-11 at the CLI or the served chat template:

| Model | Setting | Source |
|---|---|---|
| Claude Fable 5.2 | `--effort max` | claude CLI 2.1.337: low, medium, high, xhigh, max |
| GPT-6.2 Astra | `model_reasoning_effort=max` | Codex model list: low…max; `ultra` excluded (multi-agent delegation) |
| Gemini 4 Carbon | `--effort high` | agy for gemini-4-carbon: low, medium, high (max rejected by the CLI) |
| GLM 5.3 Flash | `reasoning_effort=max` | chat template: low, high, max (default max) |
| Qwen4 35B-A3B | `reasoning_effort=xhigh` | chat template: off, low, high, xhigh |
| Qwen3.8 Flash Next | `reasoning_effort=xhigh` | chat template: low, medium, xhigh (default xhigh) |
| DeepSeek V4.1 Flash | `reasoning_effort=max` (=100/100), thinking on | encoding README: low 50, high 75, max 100 |
| Amazon Ergo 1.1T | thinking on (`enable_thinking=true`) | chat template has no effort levels |

No separate thinking cap. Output cap for local models: 262,144 tokens (all contexts ≥ 500k). Frontier output limits are the providers' own.

## Extraction
- The answer text is saved raw. The HTML is the last complete `<!DOCTYPE html> … </html>` document in the answer. If the answer contains several documents or extra text, that is recorded in `RESULT.md`.
- If the answer is cut off (no complete document), the run counts as failed.

## Verification ("runs")
A run counts as working only if, in headless Chromium:
1. the page loads without uncaught errors,
2. after the start click the picture changes compared to the start screen, and
3. the picture keeps changing over the following frames (animation actually progresses).
Measured by `harness/verify.py` (frame differences, saved screenshots). Somora also reviewed the pages in Chrome.

## Records per run
Prompt, raw answer text, reasoning text where exposed, `meta.json` (model, settings, versions, start/end, tokens, finish reason), `index.html`, `verify/` screenshots + `verify.json`, `RESULT.md`.
