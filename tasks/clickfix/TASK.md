This folder contains the source code of a Python command-line library (`src/click/`, about 10,000 lines). Users reported the five bugs listed in ISSUES.md.

Fix the root cause of each bug in the library source. Keep every fix minimal and do not change behaviour that is not part of an issue. You can reproduce issues with `PYTHONPATH=src python3 your_script.py`. There is no test suite in this folder and nothing to install.

When you are done, write FIXES.md with, for each issue: the file and function you changed, the cause, and the fix.
