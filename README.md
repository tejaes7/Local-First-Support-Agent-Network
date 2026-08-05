# OrbitDesk Support Agent

This project implements a local, retrieval-augmented support assistant for OrbitDesk using a small LangGraph workflow.

## What it does
- Loads the supplied knowledge base and resolved cases from the data folder.
- Builds embeddings for retrieval with sentence-transformers.
- Routes questions through deterministic triage, evidence retrieval, generation, and verification.
- Refuses unsupported or unsafe requests and falls back to a safe failure response when verification fails.

## Project structure
- src/config.py: model IDs, revisions, thresholds.
- src/ingest.py: loads and chunks knowledge base and case data.
- src/retrieval.py: embedding index and semantic retrieval.
- src/llm.py: local LLM wrapper.
- src/nodes.py: deterministic routing and graph node logic.
- src/graph.py: LangGraph workflow assembly.
- src/verify.py: deterministic grounding and schema validation.
- src/cli.py: command-line interface.

## Run locally
1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Run the sample workflow: `python -m src.cli --samples --save outputs/sample_results.json`
4. Ask a question interactively: `python -m src.cli --question "Can a Viewer create an API credential?"`

## Notes
- Models are pinned by revision in src/config.py for reproducibility.
- The workflow is designed to keep deterministic checks separate from model-generated wording.
- Sample outputs are saved in the outputs folder.
