# Student fixture catalog

**Remote pilot (GitHub App installed):** use mono-repos `gaganpasupuleti/skillrivet-student-fixtures-python` and `gaganpasupuleti/skillrivet-student-fixtures-java` with SHAs in `skillrivet-platform/web/src/lib/pilotFixtures.ts` and `sandbox/student-source-map.json`. URLs under `skillrivet-fixtures/*` in `manifest.json` are catalogue references; the App is **not** installed on that org — do not use them for pilot dispatch until installation is added.

# Commits (skillrivet-fixtures catalogue)
| fixtureKey | expected | SHA |
| --- | --- | --- |
| PY-002-good | pass | `e0cddb4268e478cc709a99f6d649c881be2b0f92` |
| PY-002-bad-inventory | fail | `de0cbcc01ab598f3cfcb0630a7a0f28f7e9a6183` |
| PY-002-bad-auth | fail | `9f2b512503d8b352fb290a4080d1db3e00c72bfe` |
| PY-002-missing-file | fail | `0e63179ed74fd2553afd6ac2412957807dbc680b` |
| PY-002-alt-valid | pass | `e87c4df33f2b67232283cbef2d12c0fd7ba0ec67` |
| PY-002-corrected-bad | fail | `18c17c1c8c97a93756c5ab6969251751dc349965` |
| PY-002-corrected-good | pass | `fe14c6716d01d7a2e0c1427e9f11b7ebd7391480` |
| JV-009-good | pass | `33f0a54f949ea9152a30837bfcfb4a90ee8fa398` |
| JV-009-bad-order | fail | `f4740d861f09db810b6b7fd9582625d695021f79` |
| JV-009-bad-rest | fail | `a1893a4b6d778bf124617868ebc6f4f54d063677` |
| JV-009-bad-auth | fail | `51a2419ce17d5ca754ba7c3338a221d82ea8fc60` |
| JV-009-compile-fail | fail | `823bc3f28b83ae39486e4a896d6589526ad61e92` |
| JV-009-alt-valid | pass | `bbbaf4601199073a296659f225e1ab3a80c6a8cb` |
| JV-009-corrected-bad | fail | `77ea22cdae765faac9364e7bf2540e597e5d2b48` |
| JV-009-corrected-good | pass | `f0efc50074de5e5591da3fe5a1d362901b58ef1f` |
