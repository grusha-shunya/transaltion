from faster_whisper import WhisperModel

model_size = "/home/uwcuser/shunyalabs_demo/backend/model/medasr-v3-ct2"

model = WhisperModel(model_size, device="cuda", compute_type="float16")
segments, info = model.transcribe("/home/uwcuser/translation-poc/0024_001_telephone_11.wav", beam_size=5,language="ja", task="transcribe",condition_on_previous_text=False)

for segment in segments:
    print("[%.2fs -> %.2fs] %s" % (segment.start, segment.end, segment.text))