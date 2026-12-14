Create a single, self-contained HTML file that shows a fully automatic, cinematic 3D animation of a real AI server being assembled: "Cerebro".

Technical rules:
- Exactly one HTML file. You may load three.js (and its addons such as OrbitControls) from a public CDN via an importmap. No other external assets: no images, no textures, no 3D model files, no audio files. Everything (geometry, materials, labels, sound) is generated in code.
- It must run in a current desktop Chrome by just opening the file.
- Sound is required: generate it procedurally with the Web Audio API (e.g. clicks when parts lock in, screw sounds, fans spinning up, a power-on/boot sound, optional subtle music). Browsers block audio until a user gesture, so show a clear start overlay ("Click to start"); after that click the whole sequence runs by itself without any further interaction. Also offer a mute toggle.
- Total duration roughly 60–120 seconds, then the finished server keeps slowly rotating. A "Replay" button restarts the sequence.
- The user may orbit the camera with the mouse at any time, but the default automatic camera work must look good on its own.

Content — the real parts list of Cerebro (use these exact names in on-screen labels):
1. Chassis: SilverStone RM52 — 5U rackmount server case
2. Mainboard: ASUS Pro WS WRX90E-SAGE SE (EEB, socket sTR5, 7 PCIe 5.0 x16 slots)
3. CPU: AMD Ryzen Threadripper PRO 9965WX — 24 cores / 48 threads
4. Memory: 8× 32 GB DDR5-5600 ECC RDIMM = 256 GB (all 8 channels populated)
5. GPUs: 4× NVIDIA RTX PRO 6000 Blackwell Max-Q — 96 GB each, 384 GB VRAM total, dual-slot blower cards, mounted side by side
6. CPU cooling: SilverStone XE360-TR5 — 360 mm AIO liquid cooler, radiator mounted at the front of the case
7. Power supply: Seasonic PRIME PX-2200 — 2200 W
8. Storage: Samsung 990 PRO 1 TB (system), Samsung 990 2 TB, Crucial T705 4 TB PCIe 5.0 (models) — three M.2 NVMe SSDs
9. Fans: 6× Noctua NF-F12 industrialPPC-3000 PWM (front intake) and 1× Noctua NF-A14 industrialPPC-3000 PWM (rear exhaust)
10. 2× Arctic Case Fan Hub (fan distribution)

Sequence:
A) Presentation: each part appears one after another, is shown and described with a short label (name + key spec), with suitable camera moves.
B) Assembly in a plausible real order: open chassis → mainboard on standoffs → CPU into socket → 8 RAM modules → M.2 SSDs → AIO radiator with fans at the front and pump block on the CPU → case fans and hubs → power supply → 4 GPUs into the PCIe slots → cables.
C) Finale: lid closes, server powers on (LEDs, fans spin up, matching sound), a final title card "Cerebro — 4× RTX PRO 6000 · 384 GB VRAM · 256 GB RAM".

Make it look as good, accurate and polished as you can. Respond with only the complete HTML file, nothing else.
