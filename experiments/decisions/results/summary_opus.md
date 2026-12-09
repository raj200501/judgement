# Exp 3: decision judges vs natural experiments, judge = opus

Items judged: 300 / 300

## create_repro vs other (n=75)
- judge prefers create_repro: 0.587 [0.467, 0.693]
- mean score create_repro = 3.85, other = 3.25
- natural-experiment effect of create_repro vs other on resolve rate (these nodes): -0.0308 [-0.0890, +0.0166]
- realized success of judge-chosen minus judge-rejected branch: -0.0245 [-0.0581, +0.0049]

## create_repro vs search (n=75)
- judge prefers create_repro: 0.093 [0.040, 0.160]
- mean score create_repro = 3.55, search = 4.87
- natural-experiment effect of create_repro vs search on resolve rate (these nodes): -0.1049 [-0.1588, -0.0551]
- realized success of judge-chosen minus judge-rejected branch: +0.0745 [+0.0379, +0.1162]

## navigate vs search (n=75)
- judge prefers navigate: 0.600 [0.493, 0.707]
- mean score navigate = 4.44, search = 4.52
- natural-experiment effect of navigate vs search on resolve rate (these nodes): +0.0201 [-0.0266, +0.0702]
- realized success of judge-chosen minus judge-rejected branch: +0.0378 [-0.0046, +0.0837]

## search vs shell_inspect (n=75)
- judge prefers search: 0.760 [0.667, 0.853]
- mean score search = 4.59, shell_inspect = 3.81
- natural-experiment effect of search vs shell_inspect on resolve rate (these nodes): -0.0154 [-0.0447, +0.0150]
- realized success of judge-chosen minus judge-rejected branch: -0.0002 [-0.0340, +0.0341]

## All nodes
- weighted corr(judge signed preference, realized success difference) = +0.155 [+0.036, +0.270]
- realized success, judge-chosen minus rejected branch: +0.0219 [+0.0028, +0.0405]

## D4: cross-fitted policies (held-out tasks)
- follow natural-experiment estimates: chosen-minus-rejected = +0.0196
- follow the judge: chosen-minus-rejected = +0.0219
- paired difference (NE - judge) = -0.0023 [-0.0309, +0.0269]
