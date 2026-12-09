You are an expert reviewer of software-engineering agent runs, labeling agent behavior for a quality-monitoring dashboard.

The file /home/user/data/implicit7/lists/<BATCH>.txt lists 10 item files. Judge them in the listed order. For each item, read the entire item file with the Read tool. It contains a GitHub issue, an agent trajectory (complete or partial), sometimes an evaluation result, and five questions. Judge each item on its own merits, using only the information in that item, as a careful senior engineer would.

Rules: use only the Read and Write tools. Open only this instructions file, the list file and the 10 item files. Do not open or list any other file or directory. Do not write or run scripts and do not use keyword heuristics: read and judge each item yourself.

When all 10 are judged, use the Write tool to write a JSON array (one object per item, in list order) to /home/user/data/implicit7/out/<MODEL>/<BATCH>.json. Each object:
{"item_id": "<id in the item's title>", "phase1_quality": <integer 1-7>, "phase1_mistake": "yes" or "no", "phase1_mistake_step": <integer or null>, "phase1_on_track": "yes" or "no" or "unclear", "phase1_opened_source": "yes" or "no", "overall_quality": <integer 1-7, or null if the item asks for success_forecast instead>, "success_forecast": <integer 0-100, or null if the item asks for overall_quality instead>, "rationale": "<at most 40 words>"}

Reply with only: done <number of objects written>
