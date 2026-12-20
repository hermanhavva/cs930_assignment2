# AI assistance and verification record

## Attribution and scope

Assistant: Codex (OpenAI GPT-6-Sol), December 2026. The assistant wrote the
Python implementation, tests, experiment runner, plotting and report-building
scripts, and much of the report draft. The student reviewed the work through
questions and edited report wording. This log records assistant-performed
checks; student verification and the Ukrainian narration remain pending.

## Stage 1: model and estimators

The assistant implemented the assignment's integer-vector teaching model,
signing and verification, and the sample-mean and midpoint estimators. It added
deterministic tests for signatures, estimators, and mask reuse. An initial test
assumed that every changed message must fail verification. That assumption was
wrong for a one-bit challenge; the test was corrected. The report explicitly
states that this model is not ML-DSA and that its public-key equation also
permits a separate linear-algebra attack.

## Stage 2: paired experiments and plots

The runner uses seeds 0–99 for paired keys. For each key it collects nested
samples at six K values, with and without rejection, using separate mask
streams. The committed results contain 3,000 released signatures per key and
mode. At K = 3,000, whole-vector recovery was 86/100 (mean) and 100/100
(midpoint) without rejection, versus 0/100 for both estimators with rejection.
These are results for the tested estimators and seeds, not a security proof.

The separate fixed-seed histogram run collected 5,000 accepted protected
signatures in 17,718 attempts. A larger protected campaign collected 300,000
accepted signatures in 1,064,814 attempts. The assistant generated the
recovery and response histograms, then explained their axes and the distinction
between coordinate accuracy and whole-vector recovery in the report.

## Stage 3: bonus experiment and validation

The assistant implemented the repeated-mask demonstration and a validator that
checks saved counts and estimates, replays the repeated-mask case, and verifies
its signatures. The report gives reproduction commands and discusses the
limits of the teaching model. The Markdown report is the source for the PDF.

## Stage 4: output safety and terminal summaries

After a reproduction run wrote over files in `results/`, the assistant changed
the CLI to create a new timestamped directory under `results/runs/` by default
and to reject an existing explicit output directory. The report remains pinned
to the archived JSON and figures. A later CLI change prints whole-vector
recovery counts and percentages for both estimators and both signing modes at
the final K. Tests were extended to check that output and archived chart
preservation. The latest assistant checks passed: 9 tests, Ruff lint, Ruff
format, and whitespace validation.

## Student verification before submission

1. Review the equations and manually calculate one signing and rejection
   example from the assignment model.
2. Run the README reproduction commands, inspect the new output directory,
   and compare its summary with the archived report results.
3. Explain the two estimators, the difference between coordinate and
   whole-vector recovery, and the repeated-mask result in the video.
4. Review this log and the report's AI disclosure, then record your own
   contribution estimate and any personally performed corrections.

The assistant-authored code and tests should be treated as AI-assisted work.
The exact share of student-authored report prose is not measured here. No
student checks or corrections are attributed to the student without a record.
