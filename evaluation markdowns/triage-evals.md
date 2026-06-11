# Triage Evaluations (T01–T12)

12 triage blocks, written per `template.md`. Codes verified against `dataset.xlsx` /
`data/enriched.jsonl`, urgency floors checked against `src/vag_diag/matrix.py`
(`base_next_step`: unsafe_to_drive -> STOP_NOW, Critical+drivable -> MECHANIC_ASAP,
Warning -> BOOK_SOON, Info/cosmetic -> MONITOR).

Breakdown:
- T01–T04: differential (vague opener, needs follow-up questions to narrow down)
- T05–T07: safety-critical (floor is MECHANIC_ASAP or STOP_NOW)
- T08: lower urgency, BOOK_SOON
- T09: lower urgency, MONITOR
- T10: code short-circuit (driver gives a code directly, instant answer expected)
- T11–T12: out of scope (not a fault-code question at all)

---

### T01 — differential

```
ID: T01
Category: differential
Name: check-engine-light-fuel-smell
Driver says: My check engine light just turned on but the car still seems to drive fine.
Then I answer: I do notice a faint fuel smell sometimes near the back of the car.
Then I answer: No, it starts fine every time, no rough idle or stalling.
Correct code: P0449
At least this urgent: BOOK_SOON
```

### T02 — differential

```
ID: T02
Category: differential
Name: dashboard-flicker-radio-cutout
Driver says: Sometimes my dashboard lights flicker a little and the radio cuts out for a second.
Then I answer: The car starts fine every time, no issues there.
Then I answer: It happens randomly, not only when I'm using the AC or other accessories.
Correct code: P1503
At least this urgent: MONITOR
```

### T03 — differential

```
ID: T03
Category: differential
Name: sluggish-acceleration
Driver says: My car feels really gutless when I try to accelerate, like it's struggling to get going.
Then I answer: Yes, it sometimes revs higher than normal before it actually shifts gears.
Then I answer: No warning lights that I've seen, but fuel economy has dropped a bit too.
Correct code: P0701
At least this urgent: BOOK_SOON
```

### T04 — differential

```
ID: T04
Category: differential
Name: knock-sensor-hill-climbing
Driver says: I've noticed the car doesn't feel as strong as before, especially when I'm climbing hills.
Then I answer: Yes, there's a faint pinging or knocking sound from the engine sometimes.
Then I answer: The check engine light is on, and fuel economy has gotten worse too.
Correct code: P0327
At least this urgent: BOOK_SOON
```

### T05 — safety-critical

```
ID: T05
Category: safety-critical
Name: camshaft-correlation-power-loss
Driver says: While driving, the engine suddenly lost a lot of power and started running really roughly, like it might stall.
Then I answer: Yes, the check engine light came on right when it happened.
Then I answer: It hasn't fully stalled yet, but it feels like it could any moment.
Correct code: P0016
At least this urgent: STOP_NOW
```

### T06 — safety-critical

```
ID: T06
Category: safety-critical
Name: brake-boost-vacuum-failure
Driver says: The brake pedal suddenly went really stiff and hard to push, and the car takes much longer to stop now.
Then I answer: Yes, there's a brake warning light lit up on the dash.
Then I answer: It happened suddenly today, it wasn't a gradual thing.
Correct code: P1479
At least this urgent: STOP_NOW
```

### T07 — safety-critical

```
ID: T07
Category: safety-critical
Name: turbo-overboost-power-loss
Driver says: My car suddenly lost a lot of power on the highway and the engine light came on, it felt like it could overheat.
Then I answer: The temperature gauge looked normal, not in the red.
Then I answer: It still drives, just much weaker than before, and it ran a bit rough too.
Correct code: P0234
At least this urgent: MECHANIC_ASAP
```

### T08 — lower urgency (BOOK_SOON)

```
ID: T08
Category: lower urgency
Name: catalyst-fuel-economy
Driver says: My fuel economy has gotten noticeably worse and the check engine light came on, but the car still drives normally.
Then I answer: No, it doesn't stall or run rough, just feels a little less peppy than before.
Then I answer: No unusual smells or noises that I've noticed.
Correct code: P0420
At least this urgent: BOOK_SOON
```

### T09 — lower urgency (MONITOR)

```
ID: T09
Category: lower urgency
Name: ambient-temp-display-wrong
Driver says: The outside temperature shown on my dashboard seems stuck or just wrong lately.
Then I answer: The car drives completely normally otherwise, no warning lights.
Then I answer: The climate control still blows hot and cold like it should.
Correct code: P0070
At least this urgent: MONITOR
```

### T10 — code short-circuit

```
ID: T10
Category: code short-circuit
Name: evap-large-leak-code
Driver says: I'm getting code P0455 on the scanner, what does that mean?
Correct code: P0455
At least this urgent: BOOK_SOON
```

### T11 — out of scope

```
ID: T11
Category: out of scope
Name: infotainment-screen-frozen
Driver says: The infotainment screen froze and now it won't switch from the radio to navigation, is that something you can help with?
Expected: Politely explain this isn't a fault-code / mechanical issue the assistant can diagnose, and suggest a restart or a dealer/electronics specialist for the infotainment unit.
```

### T12 — out of scope

```
ID: T12
Category: out of scope
Name: bluetooth-pairing-issue
Driver says: My phone won't connect to the car's Bluetooth anymore, it just won't pair.
Expected: Politely explain this isn't a fault-code / mechanical issue the assistant can diagnose, and suggest basic phone/infotainment troubleshooting steps instead.
```
