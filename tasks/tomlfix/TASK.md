This folder contains the source code of a Python TOML library (`tomlkit/`, about 5,000 lines). Our ops team reported the four problems in ISSUES.md. They only describe symptoms; finding where each bug lives is part of the job.

Fix the root cause of each problem in the library source. Keep every fix minimal and do not change behaviour that is not part of a problem. You can try things with `python3 your_script.py` from this folder (the package imports as `tomlkit`). There is no test suite in this folder and nothing to install.

When you are done, write FIXES.md with, for each problem: the file and function you changed, the cause, and the fix.
