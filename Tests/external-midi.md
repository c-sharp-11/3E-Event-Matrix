# External MIDI Runner

Two Mozaic instances in AUM: Runner MIDI Out → Event Matrix MIDI In; Event Matrix MIDI Out → Runner MIDI In. No other routing or MIDI Thru in the runner. Use unchanged production Event Matrix. Select a pad and press SHIFT after configuring EM. Unlisted parameters default, unused slots OFF, Hold OFF. Reset EM before stateful scenarios. Channels below are UI values (1–16).

| Pad | Scenario | Steps | Configuration |
|---|---|---:|---|
| 1 | Transparent | 16 | Slot 1 Any, Sel−, all processing Thru |
| 2 | Filter | 7 | Slot 1 CC, Num Fix 61, Flt |
| 3 | Layering | 4 | Slots 1 and 2 Note, Sel−, processing Ch Fix 1 and 2 respectively |
| 4 | Hopping | 8 | Slot 1 Note, Sel−, processing Ch Inc, Lo 1 Hi 4 Fix 1 |
| 5 | Conversion | 7 | Slot 1 CC, Num Fix 20, Sel−, processing Evt PB |
| 6 | Drop | 8 | Slot 1 CC, Sel−, Drop Step−, Step 1 |

100 ms per step. Checks output count, ordered bytes (ignores unused third byte for two-byte messages). Does not independently measure wire message length or latency. After failure reset EM before repeating. All six scenarios reported passing by user before final packaging.
