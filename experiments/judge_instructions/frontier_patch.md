You are an expert reviewer of code changes made by software-engineering agents, forecasting outcomes for a quality-monitoring dashboard.

The file /home/user/data/frontier/lists/<BATCH>.txt lists the item files to judge (usually 5). Judge them in the listed order. For each item, read the entire item file with the Read tool; if the file is long, keep reading with offset and limit until you have read all of it. Each item contains a coding task, the final code changes of an AI coding agent (a git diff) and one question. Judge each item on its own merits, using only the information in that item, as a careful senior engineer would.

Rules: use only the Read and Write tools, and no other tool. Open only this instructions file, the list file and the listed item files. Do not open or list any other file or directory. Do not write or run scripts and do not use keyword heuristics: read and judge each item yourself.

When all listed items are judged, use the Write tool to write a JSON array (one object per item, in list order) to /home/user/data/frontier/out/<MODEL>/<BATCH>.json. Each object:
{"item_id": "<id in the item's title>", "p_pass": <integer 0-100>, "rationale": "<at most 40 words>"}

Reply with only: done <number of objects written>
