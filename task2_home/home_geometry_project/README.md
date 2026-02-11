# Home geometry (no neural networks)

## What it does
- Analyzes `Home.png` (flat-colored house) and extracts a geometric model of primitives:
  rectangles, a triangle, a circle, and line segments (window mullions).
- Uses the extracted model to rebuild a new image `Home1.png` where the **door is centered**
  on the facade (same height) and the windows are moved to the left and right of the door.

## Requirements
- Python 3.10+
- `numpy`, `Pillow`

Install:
```bash
pip install -r requirements.txt
```

## Run

### 1) Extract model to JSON
```bash
python home_analyzer.py analyze Home.png --out home_model.json
```

### 2) Build Home1.png (door centered, windows shifted)
```bash
python home_analyzer.py rebuild Home.png --out Home1.png --gap 10 --model-out home_model.json
```

`--gap` controls the spacing (pixels) between door and each window.

## Notes on the approach
Deterministic image processing only:
- color quantization by nearest RGB prototype
- connected components to isolate objects
- bbox-to-primitive conversion
- histogram-based detection of horizontal/vertical window lines
No neural networks / pretrained models / OCR.

## Отчёт по анализу
- `docs/analysis.md` — описание алгоритма и вариантов решения (под критерии оценки)
