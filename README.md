# Kingdom Day

A phone-first planner for a day at Magic Kingdom. One HTML file, no build step.

Vibe-coded by ALR.

## Use it

Hosted at https://alraventos.github.io/kingdom-day/ (HTTPS, so GPS works).
Open it on the phone and use Share -> Add to Home Screen.
The first time it opens, a short walkthrough steps through each tab and points at what it is explaining; skip it, or tick "Don't show again". The Us tab has a "Show the tour" button to replay it.

## Screenshots

Replaying 7 December with the Princess day list, a 92 cm little one and a nap at 13:15.

<p>
<img src="docs/shots/now.jpg" width="145" alt="Now tab: the next pick with wait, walk and ride time, then ranked alternates">
<img src="docs/shots/rides.jpg" width="145" alt="Rides tab: one-tap lists, filters, wait coins and the want/must pick circle">
<img src="docs/shots/plan.jpg" width="145" alt="Plan tab: arrival, crowd and Multi Pass settings, bookings to make, then the timed day">
<img src="docs/shots/map.jpg" width="145" alt="Map tab: lands, paths, top picks numbered and the dashed route to the next one">
<img src="docs/shots/us.jpg" width="145" alt="Us tab: riders and heights, fit switch, walking pace and the nap window">
<img src="docs/shots/tour.jpg" width="145" alt="The first-open walkthrough spotlighting the Now card">
</p>

## Run it locally

```bash
python3 serve.py
```

It prints two addresses. Open the phone one on the same Wi-Fi, then in Safari use
Share -> Add to Home Screen to get a full-screen app with no browser chrome.

You can also just open `index.html` directly in a browser.

## What it does

- **Now**: the single best thing to do next, given where you stand, the live standby waits,
  the walk along the park's paths, held Lightning Lane windows, wanted shows, the nap and who
  is tall enough. Ranked alternates below it, then today's shows, then which Lightning Lane is worth booking
  next: the open return times ranked by standby minutes saved at that time, weighted toward
  your musts, leaving out windows you hold and rides you have done. Tap Done and it plans on from that ride.
- **Rides**: every attraction by land with a wait coin, posted minimum heights in cm and
  Lightning Lane status. Three one-tap lists (Princess day, Pirates & space, Big kid thrills),
  filters for your list, what is open and what fits everyone. Tap the circle once for want, twice for must; tap the name for
  details, to mark it done or to type a Lightning Lane window.
- **Plan**: a timed day built from your picks, with the Multi Pass bookings to make and when
  to rebook. See the Plan tab section below.
- **Map**: drawn from the real layout: Main Street and its shops up to the hub and the castle,
  the Rivers of America around Tom Sawyer Island, the railroad through its three stations, the
  mountains, TRON, the Speedway and Dumbo as small landmarks. Dots coloured by wait, your top
  picks numbered and a dashed line along the paths to the next one. Tap a dot to open it or to say
  you are standing there.
- **Us**: party names and heights, the "only rides everyone fits" switch, walking pace, the
  nap window, notes, a leaving-the-hotel checklist and practical tips.

Wait times come from the public ThemeParks.wiki API and refresh every two minutes
(the ring at the top right shows the countdown, tap it to refresh now). Everything you
enter stays in the phone's browser storage.

## Location

GPS only works when the page is served over HTTPS or from localhost. Over plain
http on your Wi-Fi the phone will refuse it, so use "Tap to change where you are" to pick a
land, or tap a dot on the map and choose "I'm here". If you want real GPS on the phone,
drop `index.html` on any free static host (Netlify Drop, GitHub Pages) and open that
address instead.

### Splitting up

The app only knows the phone it runs on; it has no server, so it cannot show where the rest of the family is. For that, share locations with each other once in Apple's Find My (People tab, Share My Location) and it keeps working while the phones are locked, which a web app cannot do. On an iPhone the Map tab shows an "Open Find My" button that jumps straight to it.

## Data notes

Height minimums are the posted values as of late 2026: Barnstormer 89 cm, Tomorrowland
Speedway 81 cm (137 cm to drive alone), Seven Dwarfs 97 cm, Big Thunder and Tiana's 102 cm,
Space Mountain 112 cm, TRON 122 cm. If a child is within a centimetre, check the sign.

## One-tap lists

Three chips at the top of Rides add a whole day's picks at once. Only one list is on at a time: choosing another swaps it in, and tapping the active one again clears it. Picks you added by hand stay.

- **Princess day (little one)**: Cinderella and Tiana, Belle, Ariel, the visiting princesses, Peter Pan, Small World, the carrousel, Dumbo, Pooh, Little Mermaid, Magic Carpets, the PeopleMover, the parade, the castle show and the fireworks. Turns on "only rides everyone can ride".
- **Pirates & space (little one)**: Pirates of the Caribbean, Buzz Lightyear, the Jungle Cruise, A Pirate's Adventure, the treehouse, Magic Carpets, Dumbo, the Barnstormer, the Speedway, Astro Orbiter, the PeopleMover, Monsters Inc., Meet Mickey, the parade and the fireworks. Also turns on "only rides everyone can ride".
- **Big kid thrills (9+)**: Seven Dwarfs Mine Train, Space Mountain, TRON, Big Thunder, Tiana's Bayou Adventure, Haunted Mansion, Pirates, Buzz, the Jungle Cruise, the Speedway, Monsters Inc., Astro Orbiter, the Mad Tea Party and the fireworks. Heights still apply: TRON needs 122 cm, Space Mountain 112 cm, so the Us tab flags anyone too short.

## Lightning Lane and shows

In a ride's detail sheet, type the start time of a Multi Pass window you booked. The planner
then recommends that ride as soon as the window is open, holds it until then, and never
suggests a ride you could not finish before the window closes. Mark a parade or the fireworks
as a want and the same rule applies to its start time. When nothing on the list fits before
the next window or show, the Now tab says where to be, by when, and how much spare time you have.

## Plan tab

Pick attractions on the Rides tab (or use a one-tap list), then open Plan: a timed day in the order the planner would take you, from the gate at the time you give or from where you stand right now if the park is open. It runs the Now tab's scoring forward on expected waits (each ride's typical wait shaped by the time of day, anchored on the posted waits for the next 45 minutes), walks the park's paths through the castle hub, moves on from each stop, and respects held Multi Pass windows, wanted shows (their last performance), the nap, heights and the crowd level you choose (quiet, normal, holiday). Turn on "I'll have Multi Pass" and it says which three to book at 7:00 and what to rebook after each scan; type the windows you actually get into the ride sheets and the plan reshapes. Free blocks and anything that does not fit before close are shown plainly. "Copy the plan" puts it on the clipboard as text.

## Demo replay

Open the app with `?demo=1` (locally `http://localhost:8766/?demo=1`, hosted `https://alraventos.github.io/kingdom-day/?demo=1`) to replay 7 December 2026 from the two-week test dataset instead of the live feed: synthetic waits, not a real day's history. A bar above the tabs has a clock slider and a play button; `&t=13:30` opens at that time. The demo comes with a ready-made family (two adults and a 92 cm little one), the Princess day list, a nap from 13:15 to 14:45 and three held Multi Pass windows, kept apart from your real list. Mark rides done, move yourself on the map and drag the clock to see the Now tab change its mind.

## Nap window

In the Us tab, set when the little one sleeps (for example 13:15 to 14:45). From then on nothing is suggested that would finish after the nap starts, a "Free time" card tells you to wind down when nothing fits, the Now tab shows a "Let her sleep" card with the minutes left and the next commitment while she is asleep, and Lightning Lane return times that fall inside the nap are flagged "in the nap". Tap the × next to the times to clear it. The replay in `sim/nap.py` uses the same rule.

## Replay test

`sim/simulate.py` builds a synthetic two-week wait dataset (no public source offers real
history) and replays a 12-ride list plus the parade and fireworks through the app's scoring, a
pre-planned clockwise route and a random order, each with and without Multi Pass, from 140
random starts. `sim/build_report.py` turns the results into `sim/report.html`.

Walks follow the park's paths (through the castle hub between lands that do not touch, then a 1.2 winding factor), and every strategy walks on from wherever its last ride left it, exactly as the app does: marking a ride done moves you to it unless GPS is on.

Findings that shaped the app: a walking minute weighs eight queue minutes and the blend is
40% wait, 60% walking (finish time is flat across blends, walking is not); with Multi Pass a
good pre-planned route finishes about as fast as the recommender (5 min faster at the median,
app first on 41% of days), while the app saves 22 minutes of queuing and walking and 0.5 km per visit;
without Multi Pass the app finishes 14 min earlier and wins 77% of days. What matters most is arriving at opening,
then Multi Pass booked for the three biggest savings with windows about 30 minutes apart.

## Princess day replay (21 December)

`sim/princess.py` replays the toddler list from the Princess day preset (12 attractions, Cinderella and Belle as musts, the 3 pm parade and the 4 pm castle show as commitments) on the 14 synthetic days scaled to Christmas-week crowds (waits x1.35, princess meets up to 75 min), arriving at the gate at 9:00, 9:30 or 10:00. Results in `sim/princess.json`.

| Per visit, 140 runs each | App | Written plan | Random | App + Multi Pass | Plan + Multi Pass | Random + Multi Pass |
|---|---|---|---|---|---|---|
| Finish the list (from the gate) | 10 h 05 | 10 h 00 | 10 h 34 | 5 h 06 | 4 h 51 | 5 h 16 |
| Walking, queuing, riding | 8 h 34 | 8 h 35 | 8 h 59 | 4 h 52 | 4 h 57 | 5 h 03 |
| Idle | 91 min | 85 min | 96 min | 14 min | 0 min | 13 min |
| Walking | 3.2 km | 3.6 km | 4.1 km | 3.8 km | 4.2 km | 4.5 km |
| In queues | 398 min | 393 min | 411 min | 167 min | 166 min | 169 min |
| Shows missed | 0% | 0% | 0% | 2% | 12% | 6% |

- Without Multi Pass the written plan and the app finish within 2 min of each other at the median (app first on 46% of days): with every queue long, order barely matters and the plan's rope-drop Peter Pan is the right first move anyway.
- With Multi Pass the app finishes 5 min earlier at the median, wins 56% of days, walks 0.6 km less and misses fewer shows (2% against 12% of days for the plan, which sticks to its order).
- Multi Pass itself is worth about 5 hours on this list: all twelve entries sell it, and the three princess meets are the longest standby queues of the day.

## Nap replay (21 December, leaving Davenport at 8:00)

`sim/nap.py` adds the toddler's nap to the princess replay. Tap-in at 9:15 (about 35 min drive plus car park, tram, security and monorail), asleep by 13:15 after a seven-hour awake window. Multi Pass windows are never booked into the nap or on top of a show. Results in `sim/nap.json`.

| Multi Pass, tap in 9:15, 140 runs | No nap | Stroller nap 13:15 to 14:45 | Apartment nap 13:00 to 16:30 |
|---|---|---|---|
| List done by, app | 14:26 | 17:34 | 17:45 |
| List done by, written plan | 14:14 | 17:49 | 17:45 |
| App ahead of plan, median | 3 min, 57% of days | 20 min, 79% of days | 7 min, 64% of days |
| On your feet or queuing, app / plan | 4.8 h / 5.0 h | 4.8 h / 4.9 h | 4.6 h / 4.8 h |
| Walking, app / plan | 4.0 / 4.2 km | 3.2 / 3.4 km | 3.9 / 4.2 km |
| Parade and castle show | seen | seen | lost (Frozen show at 18:15 instead) |

- A stroller nap in the park costs about 3 h 08 of list time against no nap, but keeps the parade and the castle show and ends the list by 17:34 on an average day, which leaves the evening free.
- Driving back to the apartment costs 3 h 30, loses both afternoon shows and gets the list done 10 minutes later than the stroller nap; it gains a proper bed.
- Tapping in at 9:00 instead of 9:15 only moves the stroller-nap finish from 17:34 to 17:12: the nap and the parade absorb the slack, so leaving Davenport at 8:00 is fine.
- With a nap in the day the app's edge over the written plan grows to 20 minutes (79% of days), because it refills the short gaps before the nap and between the shows that a fixed order wastes.
