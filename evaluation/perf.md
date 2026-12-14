# API timing (5 runs per request, milliseconds)

Machine: macOS-26.6.2-arm64-arm-64bit-Mach-O, arm, 10 cores, Python 3.13.5

| Request | Status | Rows | Cold | Median | Min | Max |
|---|---:|---:|---:|---:|---:|---:|
| q1 high hazard dams, many flash floods | 200 | 200 | 2159 | 1898 | 1866 | 2159 |
| q2 inspected before a flood declaration | 200 | 200 | 2610 | 2422 | 2340 | 2610 |
| q3 condition and flood events | 200 | 4 | 2345 | 2319 | 2293 | 2347 |
| q4 no emergency plan, dam failure | 200 | 110 | 240 | 240 | 238 | 248 |
| q5 counties to prioritise | 200 | 200 | 572 | 571 | 568 | 575 |
| q6 hazard types in counties with dams | 200 | 13 | 4892 | 4796 | 4777 | 4892 |
| filter: no filter (first 200 dams) | 200 | 200 | 10446 | 10407 | 10373 | 10446 |
| filter: Arizona | 200 | 200 | 57 | 57 | 56 | 64 |
| filter: high hazard, no emergency plan | 200 | 200 | 293 | 287 | 283 | 293 |
| filter: Texas, high hazard, poor condition | 200 | 105 | 34 | 33 | 30 | 35 |
| filter: Oklahoma, flood and flash flood since 2015 | 200 | 200 | 542 | 542 | 531 | 548 |
| county panel (Muskogee, OK) | 200 |  | 13 | 9 | 8 | 13 |
| CSV export (Arizona) | 200 | 390 | 60 | 60 | 59 | 62 |
| meta (filter values and counts) | 200 |  | 5 | 3 | 2 | 5 |
