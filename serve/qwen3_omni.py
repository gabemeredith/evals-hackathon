"""Host Qwen3-Omni-30B-A3B-Instruct on Modal as an OpenAI-compatible endpoint (vLLM), for the audio-native agent.

    modal deploy serve/qwen3_omni.py
URL: https://gbm66--counterops-qwen-omni-serve.modal.run/v1   model: Qwen/Qwen3-Omni-30B-A3B-Instruct
Auth: Bearer token = MODAL_PROXY_ID.MODAL_PROXY_SECRET (the same value as the Valkyrie secret modal-model-key),
stored in the Modal secret counterops-qwen-key as VLLM_API_KEY. Only the "thinker" runs: audio in, text out.
Scales to zero after 10 idle minutes, so it only costs GPU time while an eval is running.
"""
import subprocess

import modal

MODEL = "Qwen/Qwen3-Omni-30B-A3B-Instruct"
PORT = 8000

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("ffmpeg")
    .pip_install("vllm[audio]==0.34.0", "hf_transfer")
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
)
hf_cache = modal.Volume.from_name("counterops-hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("counterops-vllm-cache", create_if_missing=True)

app = modal.App("counterops-qwen-omni")


@app.function(
    image=image,
    gpu="H100:2",                    # bf16 weights are ~70 GB, split across two H100s (tensor parallel)
    secrets=[modal.Secret.from_name("counterops-qwen-key")],
    volumes={"/root/.cache/huggingface": hf_cache, "/root/.cache/vllm": vllm_cache},
    timeout=60 * 60,
    scaledown_window=10 * 60,
    max_containers=1,
)
@modal.concurrent(max_inputs=16)
@modal.web_server(port=PORT, startup_timeout=30 * 60)
def serve():
    subprocess.Popen([
        "vllm", "serve", MODEL,
        "--host", "0.0.0.0", "--port", str(PORT),
        "--served-model-name", MODEL,
        "--max-model-len", "32768",
        "--limit-mm-per-prompt", '{"audio": 1, "image": 0, "video": 0}',
        "--gpu-memory-utilization", "0.92",
        "--tensor-parallel-size", "2",
        "--trust-remote-code",
    ])
