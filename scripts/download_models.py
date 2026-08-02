
from huggingface_hub import snapshot_download, HfApi

MODELS = [
    "sentence-transformers/all-MiniLM-L6-v2",
    "Qwen/Qwen2.5-1.5B-Instruct",
]

api = HfApi()
for repo in MODELS:
    sha = api.model_info(repo).sha            # the exact revision
    path = snapshot_download(repo, revision=sha)
    print(f"{repo}\n  revision: {sha}\n  cached at: {path}\n")