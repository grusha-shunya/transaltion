"""
POC: Qwen3-ASR inference example.
Model: abar-uwc/qwen3-asr-rakuten-multilingual-18lang
"""
import torch
from qwen_asr import Qwen3ASRModel

MODEL_PATH = "/home/grusha/qwen3-asr-rakuten-multilingual-18lang"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

dtype = torch.bfloat16 if DEVICE.startswith("cuda") else torch.float32

print(f"Loading model from {MODEL_PATH} on {DEVICE} ...")
asr = Qwen3ASRModel.from_pretrained(
    MODEL_PATH,
    dtype=dtype,
    device_map=DEVICE,
    max_inference_batch_size=16,
    max_new_tokens=440,
)

# Single file transcription (auto-detect language)
audio_file = "/home/uwcuser/translation-poc/0024_001_telephone_11.wav"
results = asr.transcribe(audio=audio_file, language="Japanese")

for r in results:
    print(f"Language: {r.language}")
    print(f"Text: {r.text}")
