# Preferences: what the host likes

**This is how the system learns.** Every piece of feedback from the host becomes a rule here, with the date, their words, why it happened, and how to apply it. Read this file **before every edit**. When a rule proves itself over several videos, also fold it into `PLAYBOOK.md`, `QC CHECKLIST.md`, `style.json` or the code. Technical lessons that apply to anyone go in `LESSONS.md`.

Format: `### YYYY-MM-DD · area · short title`, then **Feedback** (their words), **Cause**, **Rule**.

Example (delete it when you add your first real entry):

### 2026-01-15 · audio · Volume must be stable
**Feedback:** "the volume goes up and down"
**Cause:** the leveler pumped between phrases; spread was 2.7 dB with 7 jumps over 3 dB.
**Rule:** accept only phrase spread ≤ 2 dB and 0 jumps > 3 dB (`pipeline/qc.py`).

---

## Audio

## Color

## Graphics

## Content / script
<!-- e.g. the host's retake marker word, how the crew calls the end of a take, terms to correct on screen -->

## B-roll

## Export

## Workflow
