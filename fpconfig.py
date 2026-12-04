"""Paths and endpoints, overridable by environment variables."""
import os, subprocess

HERE = os.path.dirname(os.path.realpath(__file__))
# Sparse clone of github.com/prove2me/formalpedia (see README, "Setup").
MIRROR = os.environ.get('FP_MIRROR', os.path.join(HERE, 'formalpedia'))
# The index (SQLite + FTS5) and the embeddings live next to the code unless told otherwise.
DATA = os.environ.get('FP_DATA', HERE)
DB = os.path.join(DATA, 'fp.db')
# An OpenAI-compatible /v1/embeddings endpoint serving Qwen3-Embedding-0.6B (llama.cpp's llama-server).
EMB_URL = os.environ.get('FP_EMBED_URL', 'http://127.0.0.1:8091/v1/embeddings')
# A /v1/rerank endpoint serving Qwen3-Reranker-0.6B (llama-server --reranking). Optional.
RERANK_URL = os.environ.get('FP_RERANK_URL', 'http://127.0.0.1:8092/v1/rerank')
# Mathlib's docs/ directory (100.yaml, 1000.yaml), ideally at the Mathlib revision prove2.me uses.
MATHLIB_DOCS = os.environ.get('FP_MATHLIB_DOCS', os.path.join(HERE, 'mathlib-docs'))


def progress(*args):
    """Optional progress hook: if FP_PROGRESS_CMD is set, run it with ARGS appended (e.g. a dashboard updater)."""
    cmd = os.environ.get('FP_PROGRESS_CMD')
    if cmd:
        subprocess.run(cmd.split() + list(args), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
