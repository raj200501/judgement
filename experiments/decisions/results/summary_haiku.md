# Exp 3: decision judges vs natural experiments, judge = haiku

Items judged: 300 / 300

## create_repro vs other (n=75)
- judge prefers create_repro: 0.387 [0.280, 0.493]
- mean score create_repro = 3.83, other = 4.04
- natural-experiment effect of create_repro vs other on resolve rate (these nodes): -0.0308 [-0.0890, +0.0166]
- realized success of judge-chosen minus judge-rejected branch: -0.0042 [-0.0366, +0.0282]

## create_repro vs search (n=75)
- judge prefers create_repro: 0.133 [0.067, 0.213]
- mean score create_repro = 3.80, search = 4.83
- natural-experiment effect of create_repro vs search on resolve rate (these nodes): -0.1049 [-0.1588, -0.0551]
- realized success of judge-chosen minus judge-rejected branch: +0.0773 [+0.0407, +0.1189]

## navigate vs search (n=75)
- judge prefers navigate: 0.493 [0.387, 0.600]
- mean score navigate = 4.33, search = 4.63
- natural-experiment effect of navigate vs search on resolve rate (these nodes): +0.0201 [-0.0266, +0.0702]
- realized success of judge-chosen minus judge-rejected branch: +0.0429 [-0.0007, +0.0883]

## search vs shell_inspect (n=75)
- judge prefers search: 0.933 [0.867, 0.987]
- mean score search = 5.13, shell_inspect = 3.48
- natural-experiment effect of search vs shell_inspect on resolve rate (these nodes): -0.0154 [-0.0447, +0.0150]
- realized success of judge-chosen minus judge-rejected branch: -0.0068 [-0.0410, +0.0290]

## All nodes
- weighted corr(judge signed preference, realized success difference) = +0.200 [+0.099, +0.293]
- realized success, judge-chosen minus rejected branch: +0.0273 [+0.0082, +0.0465]

## D4: cross-fitted policies (held-out tasks)
- follow natural-experiment estimates: chosen-minus-rejected = +0.0196
- follow the judge: chosen-minus-rejected = +0.0273
- paired difference (NE - judge) = -0.0077 [-0.0342, +0.0177]
