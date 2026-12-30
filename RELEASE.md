# liora-skill 1.1.0

Liora now uses a local contextual model to choose a guide. The planner separates deliverables and flags close decisions. The review tools track corrections, compare observations and inspect files.

[Try the workspace](https://wuviper.github.io/liora-skill/workspace.html) · [Quickstart](https://github.com/wuviper/liora-skill/blob/v1.1.0/Quickstart.md)

## Choose a download

[Standalone skill](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0.zip) · [Complete kit](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-full.zip) · [Project layouts](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-platforms.zip) · [Offline workspace](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0.html) · [SHA-256 checksums](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-SHA256.txt)

Open the HTML file directly, keep the standalone skill folder intact, or extract one inner project archive into your project. The complete kit includes examples, tests and documentation. Compare downloaded files with the checksum list before use.

The offline workspace is about 29 MB and needs a browser with WebAssembly SIMD. For local guide selection and planning, use Python 3.8+ with Node.js 18+ on PATH. The four archives inside the layouts package were checked locally. Confirm discovery and permissions in your client.

## Guide selection

On 2,002 sealed synthetic English requests, the first guide matched the assigned label **1,929 times (96.35%)** in v1.1.0 and 1,481 times in v1.0.1. Counting all seven possible near matches as errors leaves 1,922/2,002. This measures guide selection only. Answer quality and live discovery in the four clients were outside the test. [Method and limitations](https://github.com/wuviper/liora-skill/blob/v1.1.0/BENCHMARK.md)

## Licensing

Original code and documentation © 2026 wuviper under [MIT](https://github.com/wuviper/liora-skill/blob/v1.1.0/LICENSE). Modified MiniLM components retain their [Apache 2.0 license](https://github.com/wuviper/liora-skill/blob/v1.1.0/liora-skill/LICENSE-encoder.txt) and [attribution](https://github.com/wuviper/liora-skill/blob/v1.1.0/liora-skill/NOTICE-encoder.txt).
