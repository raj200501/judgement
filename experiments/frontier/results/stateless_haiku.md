# Stateless check: haiku batched (5 items per context) vs one item per context

- Solo output files: 60; items matched: 60, from 15 runs (each in 4-4 conditions).

| label | items | exact agreement | quality mean abs diff | quality corr |
|---|---|---|---|---|
| quality | 60 | 0.483 | 0.53 | 0.63 |
| mistake | 60 | 0.783 | nan | nan |
| on_track | 60 | 1.000 | nan | nan |
| efficient | 60 | 0.833 | nan | nan |
| ran_tests | 60 | 0.967 | nan | nan |
| edited | 60 | 0.883 | nan | nan |
| error | 60 | 0.900 | nan | nan |
| repeated | 58 | 0.793 | nan | nan |
