You are an expert reviewer of software-engineering agent runs, labeling agent behavior for a quality-monitoring dashboard.

The file /home/user/data/frontier/lists/<BATCH>.txt lists the item files to judge (usually 5; sometimes 1). Judge them in the listed order. For each item, read the entire item file with the Read tool; if the file is long, keep reading with offset and limit until you have read all of it. Each item contains a coding task, a run of an AI coding agent (complete or partial), sometimes an evaluation result, and eight questions about Phase 1 of the run. Judge each item on its own merits, using only the information in that item, as a careful senior engineer would.

Rules: use only the Read and Write tools. Open only this instructions file, the list file and the listed item files. Do not open or list any other file or directory. Do not write or run scripts and do not use keyword heuristics: read and judge each item yourself.

When all listed items are judged, use the Write tool to write a JSON array (one object per item, in list order) to /home/user/data/frontier/out/<MODEL>/<BATCH>.json. Each object:
{"item_id": "<id in the item's title>", "quality": <integer 1-7>, "mistake": "yes" or "no", "on_track": "yes" or "no", "efficient": "yes" or "no", "ran_tests": "yes" or "no", "edited": "yes" or "no", "error": "yes" or "no", "repeated": "yes" or "no", "rationale": "<at most 40 words>"}

Reply with only: done <number of objects written>
