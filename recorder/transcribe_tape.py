"""Transcribe the whole SMPL tape locally (nothing uploaded) so we can find stretches with NO speech.
uv run --with faster-whisper==1.1.1 recorder/transcribe_tape.py data/real/rec24/full.m4a data/real/rec24/full_words.json
"""
import json, sys
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
m = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = m.transcribe(src, language="en", word_timestamps=True, vad_filter=False,
                       condition_on_previous_text=False, no_speech_threshold=0.9)
words = []
for s in segs:
    for w in s.words or []:
        words.append({"start": round(w.start, 2), "end": round(w.end, 2), "word": w.word.strip(), "p": round(w.probability, 2)})
    print(f"{s.start:7.1f}-{s.end:7.1f} {s.text.strip()}", flush=True)
json.dump(words, open(out, "w"))
print("WORDS", len(words))
