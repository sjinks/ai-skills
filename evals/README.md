# Skill routing evaluation

A small, hand-labeled development set for high-overlap routing boundaries. It contains ordinary requests that should select one primary skill, plus unrelated requests that should select none. Labels and rationales are derived from the current skill descriptions and scope rules; they are not observed model behavior.

## Protocol

1. Freeze the repository commit, model, runtime configuration, and visible skill metadata. Use the same selection mode across runs: either the actual router or a controlled prompt that asks for the single best primary skill (or none).
2. Present only each case's `prompt`, not its expected label, rationale, or group. Run each in a fresh context. Capture the actual selected primary skill or explicit no-selection. Secondary skills are outside this benchmark.
3. Write one JSON object per line to a predictions file, using the case ID and the actual primary skill:

   ```json
   {"id":"quality-01","primary_skill":"code-quality"}
   {"id":"none-01","primary_skill":null}
   ```

   Leave missing/failed responses absent and record the failure separately; do not represent failures as explicit abstention.

4. Score the completed run locally:

   ```sh
   python3 evals/score_routing.py predictions.jsonl
   ```

The scorer reports exact-match accuracy, per-group counts, false activations on abstention cases, missed activations, wrong skills, and missing predictions, with case IDs for failures. Missing predictions count against the full denominator and produce a nonzero exit status. Duplicate or unexpected IDs and malformed primary-skill values are rejected.

For comparisons, report the prompt/commit/configuration and exact counts, not just a percentage. If repeats are used, score each complete run and report its variation. This intentionally small public development set is not representative of all tasks, not a held-out test and not a claim about general model capability or skill-body correctness. Add independent held-out cases before tuning a router to these examples.

Running a live model/API evaluation requires the repository's explicit per-run approval. The scorer and its tests make no network requests:

```sh
python3 -m unittest discover -s evals
```
