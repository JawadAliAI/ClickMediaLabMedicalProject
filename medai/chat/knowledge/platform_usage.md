---
doc_id: platform_usage
title: How to use MedAI assessments
source: medai/CONTRACT.md (authored by the MedAI team)
version: 1.0.0
licence: internal, original text
---

# How to use MedAI assessments

## Adding results
Results can be typed in manually or extracted from an uploaded lab report. Extracted results appear with status "extracted" and must be reviewed and confirmed by the patient before any assessment uses them.

## Running an assessment
Each assessment lists required and optional biomarkers. The platform checks eligibility first; if a required biomarker is missing or unconfirmed the assessment does not run and the missing items are listed. The patient starts the assessment from the Assess page; the assistant cannot run it.

## Unsupported assessments
Some specialties are listed for orientation only. Where no validated model or formula exists, the assessment is marked unsupported with a reason instead of producing a score.

## Comparing reports
Results are compared by collection date. Differences are calculated by the platform, not by the language model.
