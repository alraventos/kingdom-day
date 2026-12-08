# Kingdom Day

A phone-first planner for a day at Magic Kingdom. One HTML file, no build step.

Vibe-coded by ALR.

## Use it

Hosted at https://alraventos.github.io/kingdom-day/ (HTTPS, so GPS works).
Open it on the phone and use Share -> Add to Home Screen.

## Run it locally

```bash
python3 serve.py
```

It prints two addresses. Open the phone one on the same Wi-Fi, then in Safari use
Share -> Add to Home Screen to get a full-screen app with no browser chrome.

You can also just open `index.html` directly in a browser.

## What it does

- **Now**: the single best thing to do next, given where you are, the live standby waits,
  how far it is, and who in your party is tall enough. Three alternates below it, then
  your must-dos that are currently a bad deal, today's parade and show times, and every
  Lightning Lane return time that is open right now.
- **Rides**: every attraction by land with live waits, posted minimum heights in cm,
  Lightning Lane status, and who in your party is too short. Tap one for details and to mark
  it Want, Must, Done, or "I'm here".
- **Map**: dots coloured by wait, bigger when on your list, with your position.
  Tap a dot to open it.
- **Us**: party names and heights, the "only rides everyone fits" switch, walking pace,
  notes, a leaving-the-hotel checklist and practical tips.

Wait times come from the public ThemeParks.wiki API and refresh every two minutes
(the ring at the top right shows the countdown, tap it to refresh now). Everything you
enter stays in the phone's browser storage.

## Location

GPS only works when the page is served over HTTPS or from localhost. Over plain
http on your Wi-Fi the phone will refuse it, so use "Tap to change where you are" to pick a
land, or tap a dot on the map and choose "I'm here". If you want real GPS on the phone,
drop `index.html` on any free static host (Netlify Drop, GitHub Pages) and open that
address instead.

## Data notes

Height minimums are the posted values as of late 2026: Barnstormer 89 cm, Tomorrowland
Speedway 81 cm (137 cm to drive alone), Seven Dwarfs 97 cm, Big Thunder and Tiana's 102 cm,
Space Mountain 112 cm, TRON 122 cm. If a child is within a centimetre, check the sign.

## Lightning Lane and shows

In a ride's detail sheet, type the start time of a Multi Pass window you booked. The planner
then recommends that ride as soon as the window is open, holds it until then, and never
suggests a ride you could not finish before the window closes. Mark a parade or the fireworks
as a want and the same rule applies to its start time. When nothing on the list fits before
the next window or show, the Now tab says where to be, by when, and how much spare time you have.

## Replay test

`sim/simulate.py` builds a synthetic two-week wait dataset (no public source offers real
history) and replays a 12-ride list plus the parade and fireworks through the app's scoring, a
pre-planned clockwise route and a random order, each with and without Multi Pass, from 140
random starts. `sim/build_report.py` turns the results into `sim/report.html`.

Findings that shaped the app: a walking minute weighs eight queue minutes and the blend is
40% wait, 60% walking (finish time is flat across blends, walking is not); with Multi Pass a
good pre-planned route finishes about as fast as the recommender, which instead saves a quarter
hour of queuing and walking; what matters most is arriving at opening, then Multi Pass booked
for the three biggest savings with windows about 30 minutes apart.

## Princess day replay (21 December)

`sim/princess.py` replays the toddler list from the Princess day preset (12 attractions, Cinderella and Belle as musts, the 3 pm parade and the 4 pm castle show as commitments) on the 14 synthetic days scaled to Christmas-week crowds (waits x1.35, princess meets up to 75 min), arriving at the gate at 9:00, 9:30 or 10:00. Results in `sim/princess.json`.

| Per visit, 140 runs each | App | Written plan | Random | App + Multi Pass | Plan + Multi Pass | Random + Multi Pass |
|---|---|---|---|---|---|---|
| Finish the list (from the gate) | 10 h 14 | 10 h 04 | 10 h 32 | 4 h 55 | 4 h 58 | 5 h 18 |
| Walking, queuing, riding | 8 h 38 | 8 h 37 | 9 h 00 | 4 h 48 | 5 h 03 | 5 h 01 |
| Idle | 96 min | 87 min | 93 min | 8 min | 0 min | 18 min |
| Walking | 3.4 km | 3.7 km | 4.1 km | 4.0 km | 4.3 km | 4.4 km |
| In queues | 399 min | 393 min | 412 min | 160 min | 171 min | 168 min |
| Shows missed | 0% | 0% | 0% | 0% | 11% | 9% |

- Without Multi Pass the written plan finishes 6 min earlier than the app at the median and wins 60% of days: with every queue long, order barely matters and the plan's rope-drop Peter Pan is the right first move anyway.
- With Multi Pass the app finishes 8 min earlier at the median, wins 66% of days, walks 0.4 km less and never misses the parade; the plan misses a show on 11% of days because it sticks to its order.
- Multi Pass itself is worth about 5 hours on this list: all twelve entries sell it, and the three princess meets are the longest standby queues of the day.
