# Student fixture catalog

**Remote pilot (GitHub App installed):** use mono-repos `gaganpasupuleti/skillrivet-student-fixtures-python` and `gaganpasupuleti/skillrivet-student-fixtures-java` with SHAs in `skillrivet-platform/web/src/lib/pilotFixtures.ts` and `sandbox/student-source-map.json`. URLs under `skillrivet-fixtures/*` in `manifest.json` are catalogue references; the App is **not** installed on that org — do not use them for pilot dispatch until installation is added.

# Commits (skillrivet-fixtures catalogue)
| fixtureKey | expected | SHA |
| --- | --- | --- |
| PY-002-good | pass | `e0cddb4268e478cc709a99f6d649c881be2b0f92` |
| PY-002-bad-inventory | fail | `de0cbcc01ab598f3cfcb0630a7a0f28f7e9a6183` |
| PY-002-bad-auth | fail | `839e6fee2991369c6f0f74a9fec2b6ce0b6a1dfd` |
| PY-002-missing-file | fail | `0e63179ed74fd2553afd6ac2412957807dbc680b` |
| PY-002-alt-valid | pass | `e87c4df33f2b67232283cbef2d12c0fd7ba0ec67` |
| PY-002-corrected-bad | fail | `18c17c1c8c97a93756c5ab6969251751dc349965` |
| PY-002-corrected-good | pass | `fe14c6716d01d7a2e0c1427e9f11b7ebd7391480` |
| JV-009-good | pass | `3865bc9de9d558127877fb323c55e52a80f40665` |
| JV-009-bad-order | fail | `9c1844c38aaf15d5d0375808e02298ec7000687f` |
| JV-009-bad-rest | fail | `71c57fa3f05edcbbacae87e190408a2e0c3879fc` |
| JV-009-bad-auth | fail | `791b03a8cc69510df3252a58c524bc77938ce6cc` |
| JV-009-compile-fail | fail | `73c59791ded8a851d9323ad456e986ab63daf770` |
| JV-009-alt-valid | pass | `448feb763a4792ca221d0542902a6b7d79530585` |
| JV-009-corrected-bad | fail | `77ea22cdae765faac9364e7bf2540e597e5d2b48` |
| JV-009-corrected-good | pass | `f0efc50074de5e5591da3fe5a1d362901b58ef1f` |
