# ListenBench

ListenBench is a benchmark for models that write music as code. It checks whether a model can produce the hook, melody, rhythm, dynamics, bass, vocal line, and a requested playing style, and whether the result is melodious and on pitch.

People score the rendered audio by listening. The library does not ask a model to judge another model.

## What it covers

- Melody, pop, and rock
- Guitar riffs, fingerstyle, hybrid picking, and percussive guitar
- Piano sonata and a short symphony fragment
- An original filmi sketch and a vocal line

Every task is an original brief. The catalog does not include copyrighted songs or lyrics.

A technical check only confirms that the WAV opens, has length, and is audible. Musical quality stays with the human score.

## Install

```bash
git clone <this-repository-url>
cd <repository>
python3 -m pip install -e .
```

## Run a comparison

```bash
python3 -m listenbench tasks
python3 -m listenbench rubric
python3 -m listenbench prompt POP-01
python3 -m listenbench init runs/pilot
```

Give each model the prompt from `runs/pilot/prompts/<task>.txt`. Save the program it writes, render the WAV, then submit both:

```bash
python3 -m listenbench submit runs/pilot --model neon --task POP-01 --code piece.py --audio piece.wav
python3 -m listenbench ballot runs/pilot
```

Open each file in `runs/pilot/ballots/`. The sheet hides the model name. Fill every dimension with an integer from 1 to 5, add `judge_name`, and record it:

```bash
python3 -m listenbench score runs/pilot runs/pilot/ballots/<submission>.json
python3 -m listenbench report runs/pilot
```

## Scoring

Each dimension is scored from 1 to 5:

1. Missing or unusable
2. Present, but mostly wrong
3. Recognizable, with clear mistakes
4. Accurate, with small slips
5. Accurate, musical, and pitch-sure

The leaderboard averages human scores only.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT
