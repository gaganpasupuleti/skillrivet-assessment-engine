# Student fixture catalog

**Remote pilot (GitHub App installed):** use mono-repos `gaganpasupuleti/skillrivet-student-fixtures-python` and `gaganpasupuleti/skillrivet-student-fixtures-java` with SHAs in `skillrivet-platform/web/src/lib/pilotFixtures.ts` and `sandbox/student-source-map.json`. URLs under `skillrivet-fixtures/*` in `manifest.json` are catalogue references; the App is **not** installed on that org — do not use them for pilot dispatch until installation is added.

# Commits (skillrivet-fixtures catalogue)
| fixtureKey | expected | SHA |
| --- | --- | --- |
| PY-002-good | pass | `cb40b517e8758df6b88c69a75fca6d0a79a3386b` |
| PY-002-bad-inventory | fail | `0f79a75fed0b79e3e49490abc671fa12a3b62d5d` |
| PY-002-bad-auth | fail | `c0984d697310459a386ccf072d92cd4c81932a92` |
| PY-002-missing-file | fail | `8d8a988c4f9eb4b522e7056ac5c811704d8ca52c` |
| PY-002-alt-valid | pass | `1fc2404fac9d5403f74d227bf2f5476bb6086f1f` |
| PY-002-corrected-bad | fail | `18c17c1c8c97a93756c5ab6969251751dc349965` |
| PY-002-corrected-good | pass | `fe14c6716d01d7a2e0c1427e9f11b7ebd7391480` |
| JV-009-good | pass | `1a936347cab769bed859c6733256907376ee2cef` |
| JV-009-bad-order | fail | `f4f8231079fcd4ceb5483c938182b54553055759` |
| JV-009-bad-rest | fail | `d93664468e6a71fcbf7569137abedc31e10ffc82` |
| JV-009-bad-auth | fail | `908130efcde4b55eb5af0ad3d5647c4021303ce8` |
| JV-009-compile-fail | fail | `672df29429225486233d32b610a9cb68923164e6` |
| JV-009-alt-valid | pass | `7e4bb2231bc424d58cba267f98bdef9a5c77fd60` |
| JV-009-corrected-bad | fail | `77ea22cdae765faac9364e7bf2540e597e5d2b48` |
| JV-009-corrected-good | pass | `f0efc50074de5e5591da3fe5a1d362901b58ef1f` |
