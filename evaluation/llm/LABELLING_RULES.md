# Labelling rules — keep this open while working

`gold_sample_atharv.csv` has two columns: `title` and an empty
`labels_atharv`. Fill the second one. We're labelling the same 102 titles
independently.

Pipe-separated, exact spelling, no spaces around the pipes:
`flood|debrisFlow|fire`

Every title gets at least one label. Label every hazard the title names.

---

## The 13

```
flood        flashFlood    heavyRain      hurricane     tornado
severeStorm  winterStorm   fire           debrisFlow    damLeveeBreak
earthquake   drought       other
```

## Decided

| in the title | label |
|---|---|
| FLOOD, FLOODING, FLOODS | `flood` |
| FLASH FLOOD(ING) | `flashFlood` **only** — not also `flood` |
| HEAVY / EXCESSIVE / TORRENTIAL / RECORD RAIN(FALL) | `heavyRain` |
| HURRICANE, TYPHOON, TROPICAL STORM / DEPRESSION / CYCLONE | `hurricane` |
| TORNADO(ES) | `tornado` |
| SEVERE STORM, THUNDERSTORM, SEVERE WEATHER | `severeStorm` |
| HIGH WINDS, STRONG WINDS, WIND STORM, STRAIGHT-LINE WINDS | `severeStorm` — always, even alongside other hazards |
| HAIL | `severeStorm` |
| COASTAL STORM, NOR'EASTER | `severeStorm` |
| SNOW, SNOWSTORM, SNOWFALL, BLIZZARD | `winterStorm` |
| ICE STORM, ICING, SLEET, ICE CONDITIONS | `winterStorm` |
| MUDSLIDE, LANDSLIDE, ROCKSLIDE, DEBRIS FLOW, MUD FLOW, bare SLIDES | `debrisFlow` |
| FIRE, WILDFIRE, FIRESTORM, BRUSH FIRE | `fire` |
| EARTHQUAKE, AFTERSHOCKS, SEISMIC | `earthquake` |
| DROUGHT | `drought` |
| DAM / LEVEE / DIKE / SPILLWAY **+** FAIL / BREAK / BREACH / COLLAPSE | `damLeveeBreak` |

**severeStorm precedence.** Use it when the title names a storm with no more
specific label available. "SEVERE STORMS, TORNADOES, AND FLOODING" gets all
three — the more specific labels don't replace it, they're added alongside.

**damLeveeBreak needs both halves.** A structure word *and* a failure word.
"RESERVOIR FIRE" is a wildfire named after a place. "WATER MAIN BREAK" is not a
levee. "CROP DAMAGE" is not a dam.

**Non-natural incidents** → `other`. COVID-19, West Nile, chemical spills,
barge accidents, building collapses, power outages, the Columbia shuttle,
water contamination, El Niño effects on fishing, presidential inaugurations.
Roughly 54 titles.

## The cases this sample actually contains

**Freezing with no snow or ice named** → `winterStorm`.

Appears as "SEVERE STORM & FREEZING", "DROUGHT & FREEZING", "DROUGHT &
IMPENDING FREEZE", "SEVERE DEEP FREEZE", "SEVERE WINTER STORMS, FREEZING,
FLOODING", "...HIGH WINDS AND FREEZING TEMPERATURES".

So "DROUGHT & FREEZING" is `drought|winterStorm`, not just `drought`. Note the
classifier labelled that one `drought` alone, so it will register as a recall
miss — which is correct, and worth keeping rather than explaining away.

**Tsunami and sea-wave events** → `other`.

"TSUNAMI WAVE SURGE", "TSUNAMI WAVES", "SEISMIC SEA WAVE", "TIDAL WAVE",
"ABNORMALLY HIGH TIDES", "HIGH SURF AND WAVE ACTION".

These are seismic or tidal, not riverine or pluvial, and a coastal wave event
says nothing about water risk to an impoundment. Including them would add noise
to CQ2's flood-related set.

**Exception:** if the title also says flooding, label both. "SEAWAVE ACTION &
FLOODING" → `flood|other`. Label what the title names.

## Smaller calls, so we don't split on them

- **SNOWMELT** alone → not a label. "HEAVY RAIN, SNOWMELT & FLOODING" is
  `flood|heavyRain`, nothing for the snowmelt.
- **ICE JAMS** → not `winterStorm` on its own; it's a flooding mechanism.
  "ICE JAMS & FLOODING" → `flood`.
- **HIGH TIDE, TIDAL SURGE, STORM SURGE, HIGH SURF** → not a label by
  themselves. With flooding → `flood`.
- **GROUND SATURATION, SOIL EROSION, COASTAL EROSION** → not labels.
- **VOLCANIC ERUPTION, LAVA FLOW** → `other`. "KILAUEA VOLCANIC ERUPTION AND
  EARTHQUAKES" → `earthquake|other`.
- **AVALANCHE** → `other`, unless you'd rather call it `debrisFlow`. Decide if
  it comes up.
- **"REMNANTS OF HURRICANE X", "POTENTIAL TROPICAL CYCLONE NINE"** →
  `hurricane`. A named or numbered storm counts even if it never landed.
- **Typos are still the hazard.** "FL00DING" is flood, "TORNAODES" is tornado,
  "SEVER STORMS" is severeStorm.
- **Truncated titles** ("...AND MUD AND", "...STRAIGHT-LIN") — label what's
  visible, don't guess the cut-off word.

## When you genuinely can't decide

Pick the label you'd defend and move on. The disagreements are
useful for the evaluation, and we settle them together afterwards. Don't go
back and change answers to match a pattern you notice later.
