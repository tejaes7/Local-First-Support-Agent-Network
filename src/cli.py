import argparse, json, logging, time
from pathlib import Path

from .graph import build_graph
from .llm import LocalLLM
from .retrieval import Retriever
from . import config

DATA = Path(__file__).resolve().parents[1] / "data"


def run_once(app, question: str, qid: str = "ad-hoc"):
    t0 = time.perf_counter()
    out = app.invoke({"question": question, "question_id": qid,
                      "trace": [], "warnings": [], "attempts": 0},
                     {"recursion_limit": 12})
    elapsed = time.perf_counter() - t0
    resp = out["response"]
    print("\n" + "=" * 70)
    print(f"Q [{qid}]: {question}")
    print(f"ROUTE: {' -> '.join(out['trace'])}")
    print(f"TIME:  {elapsed:.1f}s")
    print("-" * 70)
    print(resp["answer"])
    print("-" * 70)
    print(json.dumps(resp, indent=2))
    return {"question_id": qid, "question": question, "trace": out["trace"],
            "elapsed_seconds": round(elapsed, 2),
            "grounding": out.get("verification", {}).get("grounding"),
            "response": resp}


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")
    p = argparse.ArgumentParser()
    p.add_argument("--question", help="ask a single question")
    p.add_argument("--samples", action="store_true", help="run all sample questions")
    p.add_argument("--save", help="write results to this JSON file")
    args = p.parse_args()

    print(f"[config] embed={config.EMBED_MODEL}@{config.EMBED_REVISION[:8]}")
    print(f"[config] llm  ={config.LLM_MODEL}@{config.LLM_REVISION[:8]}")
    retriever = Retriever()
    print(f"[timing] embedding model + index built in {retriever.load_seconds:.1f}s")
    llm = LocalLLM()
    app = build_graph(llm, retriever)

    results = []
    if args.samples:
        qs = json.loads((DATA / "sample_questions.json").read_text(encoding="utf-8"))
        for q in qs["questions"]:
            results.append(run_once(app, q["question"], q["question_id"]))
    elif args.question:
        results.append(run_once(app, args.question))
    else:
        while True:                      # interactive mode for the video
            q = input("\nQuestion (blank to quit): ").strip()
            if not q:
                break
            results.append(run_once(app, q))

    if args.save:
        Path(args.save).write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"\nSaved {len(results)} results to {args.save}")


if __name__ == "__main__":
    main()