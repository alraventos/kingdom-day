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

## Demo replay

Open the app with `?demo=1` (locally `http://localhost:8766/?demo=1`, hosted `https://alraventos.github.io/kingdom-day/?demo=1`) to replay 7 December 2026 from the two-week test dataset instead of the live feed: synthetic waits, not a real day's history. A bar above the tabs has a clock slider and a play button; `&t=13:30` opens at that time. The demo comes with a ready-made family (two adults and a 92 cm little one), the Princess day list, a nap from 13:15 to 14:45 and three held Multi Pass windows, kept apart from your real list. Mark rides done, move yourself on the map and drag the clock to see the Now tab change its mind.

## Nap window

In the Us tab, set when the little one sleeps (for example 13:15 to 14:45). From then on nothing is suggested that would finish after the nap starts, a "Free time" card tells you to wind down when nothing fits, the Now tab shows a "Let her sleep" card with the minutes left and the next commitment while she is asleep, and Lightning Lane return times that fall inside the nap are flagged "in the nap". Tap the × next to the times to clear it. The replay in `sim/nap.py` uses the same rule.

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

## Nap replay (21 December, leaving Davenport at 8:00)

`sim/nap.py` adds the toddler's nap to the princess replay. Tap-in at 9:15 (about 35 min drive plus car park, tram, security and monorail), asleep by 13:15 after a seven-hour awake window. Multi Pass windows are never booked into the nap or on top of a show. Results in `sim/nap.json`.

| Multi Pass, tap in 9:15, 140 runs | No nap | Stroller nap 13:15 to 14:45 | Apartment nap 13:00 to 16:30 |
|---|---|---|---|
| List done by, app | 14:23 | 17:11 | 17:52 |
| List done by, written plan | 14:18 | 17:46 | 17:48 |
| App ahead of plan, median | 7 min, 64% of days | 22 min, 86% of days | 8 min, 57% of days |
| On your feet or queuing, app / plan | 4.8 h / 5.0 h | 4.6 h / 5.1 h | 4.6 h / 4.8 h |
| Walking, app / plan | 4.0 / 4.4 km | 3.4 / 3.7 km | 4.0 / 4.5 km |
| Parade and castle show | seen | seen | lost (Frozen show at 18:15 instead) |

- A stroller nap in the park costs about 2 h 50 of list time against no nap, but keeps the parade and the castle show and ends the list by 17:11 on an average day, which leaves the evening free.
- Driving back to the apartment costs 3 h 30, loses both afternoon shows and gets the list done 40 minutes later than the stroller nap; it gains a proper bed.
- Tapping in at 9:00 instead of 9:15 only moves the stroller-nap finish from 17:11 to 17:05: the nap and the parade absorb the slack, so leaving Davenport at 8:00 is fine.
- With a nap in the day the app's edge over the written plan grows to 22 minutes (86% of days), because it refills the short gaps before the nap and between the shows that a fixed order wastes.
