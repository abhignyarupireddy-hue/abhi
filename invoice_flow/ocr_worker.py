"""Reads one PNG from stdin and prints its text boxes as JSON. Runs as its own process."""
import json
import sys

from rapidocr import RapidOCR

# Tuned to fit a 512 MB host: one thread, no memory arena, smaller detector input.
ocr = RapidOCR(params={
    "EngineConfig.onnxruntime.intra_op_num_threads": 1,
    "EngineConfig.onnxruntime.inter_op_num_threads": 1,
    "EngineConfig.onnxruntime.enable_cpu_mem_arena": False,
    "Det.limit_type": "max", "Det.limit_side_len": 960,
    "Global.use_cls": False, "Rec.rec_batch_num": 1})
result = ocr(sys.stdin.buffer.read())
boxes = []
if result.boxes is not None:
    for quad, text, score in zip(result.boxes, result.txts, result.scores):
        xs, ys = [float(p[0]) for p in quad], [float(p[1]) for p in quad]
        boxes.append((min(xs), min(ys), max(xs), max(ys), text, float(score)))
print("\n" + json.dumps(boxes))
