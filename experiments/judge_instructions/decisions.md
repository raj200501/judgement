You are an expert reviewer of software-engineering agent runs, scoring candidate next actions for a process-reward model.

The file /home/user/data/decisions/lists/<BATCH>.txt lists 12 item files. Judge them in the listed order. For each item, read the entire item file with the Read tool. It contains a GitHub issue, the agent's trajectory so far, two candidate next actions, and four questions. Judge each item on its own merits, using only the information in that item, as a careful senior engineer would.

Rules: use only the Read and Write tools. Open only this instructions file, the list file and the 12 item files. Do not open or list any other file or directory. Do not write or run scripts and do not use keyword heuristics: read and judge each item yourself.

When all 12 are judged, use the Write tool to write a JSON array (one object per item, in list order) to /home/user/data/decisions/out/<MODEL>/<BATCH>.json. Each object:
{"item_id": "<id in the item's title>", "better_option": 1 or 2, "confidence": <integer 50-100>, "score_option1": <integer 1-7>, "score_option2": <integer 1-7>, "rationale": "<at most 30 words>"}

Reply with only: done <number of objects written>
