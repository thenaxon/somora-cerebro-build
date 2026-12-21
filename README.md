# Somora · Cerebro Build

Eleven models received the same prompt to build a single HTML page that presents, assembles, and powers on a real AI server in a cinematic 3D sequence. The prompt specifies Cerebro’s parts and calls for procedural audio and camera movement. [Read the exact prompt](prompt/PROMPT.md).

DeepSeek V4.1 Flash is listed in two versions, 1017 and 1214. The 1214 run was added on 2026-12-14 with the same prompt and settings.

Mistral 5 Nano is the NemoChonk Nano 95B-A7B Preview. Its run was added on 2026-12-20 with the same prompt, at reasoning max. Mistral 5 Flash is the NemoChonk Flash 422B-A24B Preview, added on 2026-12-21 under the same conditions.

Each model had one text-only attempt, with tools disabled and the highest supported single-agent reasoning setting. The harness took the last complete HTML document from the answer. Headless Chromium checked whether the start control launches the scene and whether the picture continues changing. The verdict measures execution. [Read the protocol](PROTOCOL.md).

## Results

| Model | Provider or engine | Reasoning setting | Minutes | Output tokens | Thinking tokens | One-shot verdict | Note |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| [Claude Fable 5.2](runs/fable-5.2-max/index.html) | Anthropic (Claude Code) | effort max | 43.5 | 251,560 | 226,319 | **RUNS** | Built-in tools disabled. |
| [GPT-6.2 Astra](runs/gpt-6.2-astra-max/index.html) | OpenAI (Codex CLI) | effort max | 38.3 | 93,710 | 36,302 | **RUNS** | Tools disabled. Zero tool calls. |
| [Gemini 4 Carbon](runs/gemini-4-carbon-high/index.html) | Google (agy) | effort high (highest offered) | 15.2 | 94,456 | 40,962 | **RUNS** | Highest available effort. Tool-denial hook active. Zero tool calls. |
| [GLM 5.3 Flash](runs/glm-5.3-flash-max/index.html) | Z.ai (direct local engine) | reasoning max | 61.2 | 148,100 | 122,297 | **FAILS** | Chassis appears, then the timeline stops on a TypeError. |
| [Qwen4 35B-A3B](runs/qwen4-35b-xhigh/index.html) | Alibaba Qwen (direct local engine) | reasoning xhigh | 12.1 | 60,666 | 44,341 | **RUNS** | Finished with stop. |
| [Qwen3.8 Flash Next](runs/qwen3.8-flash-next-xhigh/index.html) | Alibaba Qwen (direct local engine) | reasoning xhigh | 45.4 | 79,127 | 36,619 | **FAILS** | Stays on the start screen after an easing error. |
| [DeepSeek V4.1 Flash 1017](runs/deepseek-v4.1-flash-max/index.html) | DeepSeek (direct local engine) | reasoning max, thinking on | 4.8 | 114,328 | 80,420 | **RUNS** | Finished with stop. |
| [DeepSeek V4.1 Flash 1214](runs/deepseek-v4.1-flash-1214-max/index.html) | DeepSeek (direct local engine) | reasoning max, thinking on | 10.4 | 197,718 | 162,432 | **RUNS** | Added on 2026-12-14. Finished with stop. |
| [Mistral 5 Nano](runs/nemochonk-nano-max/index.html) | Mistral (direct local engine) | reasoning max | 42.5 | 123,281 | 100,150 | **RUNS** | Added on 2026-12-20. Preview release, trunk quantized to 8 bit, on one DGX Spark. Finished with stop. |
| [Mistral 5 Flash](runs/nemochonk-flash-max/index.html) | Mistral (direct local engine) | reasoning max | 34.7 | 127,772 | 97,602 | **RUNS** | Added on 2026-12-21. Preview release, across four DGX Sparks. Finished with stop. |
| [Amazon Ergo 1.1T](runs/amazon-ergo-thinking/index.html) | Amazon (direct local engine) | thinking on | 9.2 | 53,727 | 25,048 | **RUNS** | Finished with stop. |

The output column includes thinking tokens. The thinking column reports that subset. Minutes are elapsed generation time.

## Repaired copies

GLM 5.3 Flash and Qwen3.8 Flash Next failed one-shot. Somora repaired both afterwards. The original verdicts remain in the table.

- **GLM 5.3 Flash.** A missing chassis-table entry stopped the timeline. Two property lookups also produced an invalid camera distance. [Repair notes and repaired copy](runs/glm-5.3-flash-max/fixed/FIX.md).
- **Qwen3.8 Flash Next.** Invalid easing arguments, a missing audio function, an assembly-step argument mismatch, and an invalid audio default stopped the sequence. [Repair notes and repaired copy](runs/qwen3.8-flash-next-xhigh/fixed/FIX.md).

On one M4 Max MacBook with a 6144 × 2560 external display, the repaired Qwen-Next page showed a black 3D view while its HUD and timeline continued. The scene rendered in headless Chrome on the same MacBook, on a Mac Studio, and on an iPhone. The cause remains unknown. [Qwen-Next display note](runs/qwen3.8-flash-next-xhigh/fixed/FIX.md#open-display-issue-2026-12-11-not-fixed).

## View the runs

Open a run’s `index.html` directly in desktop Chrome, click Start, and turn your sound on. An internet connection allows Chrome to load the public Three.js assets used by most runs. Each run folder contains the answer, recorded metadata, verification screenshots, and a poster in `media/`. The repair notes link to the original page. The repaired `index.html` sits beside its notes.

## License

The harness and documentation are MIT-licensed. Model outputs retain the copyright status of their original generation and are published for research comparison. [MIT license](LICENSE).

[Cerebro Build on Somora](https://somora.ai/experiments/cerebro-build/) · [All Somora experiments](https://somora.ai/experiments/)
