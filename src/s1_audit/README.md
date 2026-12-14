# Package Responsibilities

`datasets`, `public` and `workspace` manage frozen inputs. `runtime` prepares pinned dependencies; `inference` runs the author adapter. `grading` handles complete-run grading. `audit`, `statistics`, `replication` and `studies/` analyze evidence. `publication` exports complete runs; `release` prepares and validates the finalized audit with its single recorded generation failure. `compatibility` contains the separately tested optional guard.

Command parsing lives in `cli` and `studies.cli`. Imports do not start experiments or write project data. Scripts delegate to these modules.
