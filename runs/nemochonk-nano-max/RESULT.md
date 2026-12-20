# Mistral 5 Nano

Model version: mistralai/NemoChonk-Nano-95B-A7B-Preview, revision 8b1fcd46. Served under the name `nemochonk-nano`.

Engine: Mistral's vLLM fork with the tonyd2wild DGX Spark recipe (variant B) on one DGX Spark (GB10). The experts keep Mistral's MXFP4 weights, the trunk and output head are quantized to 8 bit at load.

Setting: reasoning max. direct engine endpoint, finish stop.
Duration 42.5 min, output 123,281 tokens (100,150 thinking).

Verify: **RUNS** (started=True, progressing=True).

One-shot, no edits by somora. A first generation was stopped by us after about 5 minutes, before any answer text, to move the job to another process supervisor. This is the first completed generation.
