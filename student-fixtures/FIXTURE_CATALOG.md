# Student fixture catalog

**Remote pilot (GitHub App installed):** use mono-repos `gaganpasupuleti/skillrivet-student-fixtures-python` and `gaganpasupuleti/skillrivet-student-fixtures-java` with SHAs in `skillrivet-platform/web/src/lib/pilotFixtures.ts` and `sandbox/student-source-map.json`. URLs under `skillrivet-fixtures/*` in `manifest.json` are catalogue references; the App is **not** installed on that org — do not use them for pilot dispatch until installation is added.

# Commits (skillrivet-fixtures catalogue)
| fixtureKey | expected | SHA |
| --- | --- | --- |
| PY-002-good | pass | `51f8b9e4773af036bcdad13fc4f65f02ca0ecd9b` |
| PY-002-bad-inventory | fail | `0c8b55d8c5b1dc304bd6cb48bb86a9d8de3a6ef5` |
| PY-002-bad-auth | fail | `1bccdba1fcd639f71268946a195bce5b37f810c6` |
| PY-002-missing-file | fail | `9720edf069d87a4e175b2c4be604849ce2979a61` |
| PY-002-alt-valid | pass | `b3e12b70fff637c14b8d4a029fe0086aba856a50` |
| PY-002-corrected-bad | fail | `18c17c1c8c97a93756c5ab6969251751dc349965` |
| PY-002-corrected-good | pass | `fe14c6716d01d7a2e0c1427e9f11b7ebd7391480` |
| JV-009-good | pass | `206ec5e472c2e5e0453c61c16e2a3943ddb85d52` |
| JV-009-bad-order | fail | `a1d2ed865aeb7a8958bc8a46d8eb6e3c9c75fa6b` |
| JV-009-bad-rest | fail | `22d6149e88381c6d30067575cd6f493ecbf5a1a0` |
| JV-009-bad-auth | fail | `8216e4058c96af876b5bf7ac5c458d7565e539f2` |
| JV-009-compile-fail | fail | `5251e560c5b7d47f2e97043d2a8d1ea1c6ebe7b8` |
| JV-009-alt-valid | pass | `cd4ebcfd03e14e074950f04a0745972e3995817e` |
| JV-009-corrected-bad | fail | `77ea22cdae765faac9364e7bf2540e597e5d2b48` |
| JV-009-corrected-good | pass | `f0efc50074de5e5591da3fe5a1d362901b58ef1f` |
