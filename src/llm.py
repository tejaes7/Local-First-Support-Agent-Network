import time, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from .config import LLM_MODEL, LLM_REVISION


class LocalLLM:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        t0 = time.perf_counter()
        self.tok = AutoTokenizer.from_pretrained(LLM_MODEL, revision=LLM_REVISION)
        self.model = AutoModelForCausalLM.from_pretrained(
            LLM_MODEL,
            revision=LLM_REVISION,
            torch_dtype=torch.float32 if self.device == "cpu" else torch.float16,
        ).to(self.device)
        self.model.eval()
        self.load_seconds = time.perf_counter() - t0
        print(f"[llm] {LLM_MODEL} @ {LLM_REVISION[:8]} "
              f"loaded on {self.device} in {self.load_seconds:.1f}s")

    def generate(self, system: str, user: str, max_new_tokens: int = 400) -> tuple[str, float]:
        msgs = [{"role": "system", "content": system},
                {"role": "user", "content": user}]
        prompt = self.tok.apply_chat_template(msgs, tokenize=False,
                                              add_generation_prompt=True)
        inputs = self.tok(prompt, return_tensors="pt").to(self.device)
        t0 = time.perf_counter()
        with torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,               # greedy → reproducible
                pad_token_id=self.tok.eos_token_id,
            )
        latency = time.perf_counter() - t0
        text = self.tok.decode(out[0][inputs["input_ids"].shape[1]:],
                               skip_special_tokens=True)
        return text.strip(), latency