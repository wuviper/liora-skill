# Contributing to liora-skill

Start with the [Quickstart](Quickstart.md). Open `liora-skill.html` locally or use the [project installation guide](Platforms.md) with a compatible assistant. The browser builds English prompts and checks text. Your assistant controls access to files and tools.

## Report a problem

Use [Issues](https://github.com/wuviper/liora-skill/issues/new/choose) with a short, invented example. Include the version, browser or client, steps, expected result and actual output. For guide selection include the requested result and suggested guide. Keep private prompts, names, credentials, attachments and local paths out of public reports.

## Submit a change

Keep changes focused. Add a passing example and a nearby case that should fail. Explain the impact and include the commands you ran in your pull request. Preserve license notices and use only examples you can share.

```sh
python3 -B -m unittest discover -s tests
python3 -B tests/test_planning.py liora-skill/scripts
python3 -B -m unittest discover -s tools
python3 -B tools/check_site.py
```

Use Python 3.8 or later and Google Chrome for the last command. See [Verification](Verification.md) for browser comparisons and [Benchmark](BENCHMARK.md) for repeating the pilot. Preserve recorded answers and report new trials separately.

The site embeds the actual workspace. After changing the source page or icon, synchronize the copies and preview from the repository root.

```sh
cp liora-skill.html docs/workspace.html
cp liora-skill/assets/liora-skill-icon.png docs/icon.png
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open http://127.0.0.1:8000/ and try both samples with a keyboard and a narrow screen.
