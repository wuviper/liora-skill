# Local guide selection

Open the standalone HTML file in a modern browser with WebAssembly SIMD. Everything needed for selection is embedded in that file. No account, server or separate model download is needed. The page is about 29 MB. First use of contextual scoring may take longer while the page prepares about 54 MB of working memory for inference.

For the command line use Python 3.8 or later with Node.js 18 or later on PATH. Keep the scripts, the assets directory and the license notices together. The Python helper starts one local Node process on demand and sends it only token numbers. The process exits with the helper. Batch mode reuses the loaded weights. The page runs the same computation inside the browser. Neither version contacts a service. Use a nonprivate description and consider what your terminal and clipboard retain.

The selector reads up to 4,096 UTF-16 units of the task, keeping the beginning and end. Phrase evidence establishes an initial order and a minimum score. Short fragments, clear requests and complex descriptions with a strong lead can keep this order. Otherwise a second classifier scores word fragments, character sequences, nearby words, and how the opening action relates to early objects. A four-block contextual encoder with a learned attention head reads up to 64 tokens, retaining both ends when necessary. A strong initial match needs support from both classifiers before it changes. When a guide moves ahead, a close score signals that the planner should flag it for review.

The selector estimates which guide can help. It does not answer a request or check a claim. Similar subjects, very short messages, long instructions, and requests for several different outputs can still lead to a poor selection. The main working language is English. Read the proposed guide against the actual outcome. For combined tasks, use the [planner](workflow.md) to track distinct outputs and their order.

The encoder attribution and license are in NOTICE-encoder.txt and LICENSE-encoder.txt in the skill folder.
