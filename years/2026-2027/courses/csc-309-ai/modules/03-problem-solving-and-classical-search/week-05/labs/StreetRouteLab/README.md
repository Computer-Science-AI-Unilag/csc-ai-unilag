# Street Route Lab — CSC 309

A standalone Python route-planning project with twelve authored, realistic-looking street diagrams. A car drives the computed route. Search uses road distance and average speed to minimise travel time. The fictional maps are teaching data, not real navigation maps.

## Run

Requires Python 3.10+ and a modern browser. No pip packages, network services or API keys are needed.

Extract the ZIP and run from inside `StreetRouteLab`:

```bash
python run.py
```

On Windows, `py run.py` is also supported. On macOS/Linux you may use `python3 run.py`. The local browser UI opens automatically; the terminal prints the URL. Keep the terminal open and use Ctrl+C to stop.

```bash
python run.py --preset 2
python run.py --port 8767 --no-browser
python -m unittest discover -s tests -v
```

Preset numbers are 1–12; the default is 6 (Diagonal Downtown). A free port is selected by default. The server listens only on 127.0.0.1. Multiple tabs share one server session; start another process for an independent session.

## Controls

1. Select any of the twelve maps. Maps 6–12 add diagonal connections, irregular intersections and interior destinations.
2. Select BFS, DFS, iterative deepening, UCS, greedy best-first or A*.
3. Click **Plan & drive**. During planning the car remains at S. Gold shows the current candidate route; teal shows the final plan. The car then follows the final road geometry to G.
4. Use **Search step** for one selection at a time, or adjust search batching/delay for automatic playback.
5. Click a road to inspect its direction, distance, average speed and computed minutes. Hover also shows its data. The complete data table is in the sidebar.
6. **Pause** freezes search or car animation; Resume continues. **Stop** invalidates the plan and leaves the car at its current displayed position. A new plan always starts at S. **Reset** returns immediately to S.

Driving playback is measured in **simulated minutes per real second**. It changes animation pacing, not road costs or route selection. Search delay is separate. One-way roads have white arrows; two-way roads have a dashed centre line. The car points along the current road segment and follows bends.

Changing map, algorithm or heuristic cancels the old plan. Algorithm/heuristic changes return the next planning run to S. Budget changes apply to a new search. Use browser full screen for projection.

## Road data and units

Twelve editable JSON files live in `data/`. Each map has junction coordinates, S/G identifiers, `km_per_unit`, road records and decorative features. A road record has:

```json
{
  "id": "R01",
  "name": "Market Avenue 1",
  "source": "S",
  "target": "A",
  "one_way": false,
  "distance_km": 1.07,
  "average_speed_kmh": 25,
  "points": [[100.0, 100.0], [366.67, 100.0]]
}
```

`Road` is an immutable Python dataclass. A one-way road yields only its forward arc; a two-way road yields forward and reverse arcs, with reversed display geometry. Arc IDs identify both road and direction.

```
travel_time_minutes = 60 * distance_km / average_speed_kmh
route_time = sum(segment_time_minutes)
```

Distances and speeds must be positive. Costs are not rounded during search; UI numbers are rounded for readability. Road geometry must connect the stated endpoints, and declared distances cannot be shorter than the geometric polyline length after coordinate conversion. That check protects the heuristic lower-bound assumption. To change a map's traffic scenario, edit speeds in its JSON and restart the app.

## Search formulation and guarantees

State: current junction. Start: S. Goal: G. Actions: legal outgoing directed road arcs. Successor: the arc destination. Cost: segment travel time in minutes.

- UCS finds a minimum-time route.
- A* uses `g + h`, where `h = 60 * straight_line_km_to_G / maximum_road_speed`. This is admissible and consistent for the validated maps. Zero heuristic makes A* equivalent to UCS.
- BFS and iterative deepening minimise road-segment count, which need not minimise travel time.
- DFS and greedy best-first have no minimum-time guarantee. Greedy uses h alone.

All methods use graph search. UCS/A* keep better costs and reopen improved states; stale queue entries are skipped. IDS resets duplicate records on each pass and keeps shallower improvements. Successors are ordered by destination then arc ID; priority ties use insertion order.

The car's progress, heading and interpolated position belong to animation, not the discrete planning state. The model assumes fixed average speeds: no live congestion, traffic lights, turn penalties or departure-time effects. Adding those constraints could require a richer state representation.

Default limits are 100,000 expansions (editable in the UI) and 15 compute seconds per search (in the model's search configuration). Playback delays are excluded from compute time. Budget stops are not proofs of no route. Frontier counts include stale pending priority entries; generated counts include candidates rejected by duplicate handling.

## Code map

- `data/map_1.json` … `map_12.json`: maps and road data.
- `lab/model.py`: Road, City, direction handling, time costs and heuristic.
- `lab/search.py`: six incremental search strategies.
- `lab/server.py`: local standard-library HTTP host.
- `lab/static/app.js`: street rendering, candidate routes and car interpolation.
- `tests/test_lab.py`: direction/cost checks, all six algorithms on all maps, A*/UCS comparison and heuristic validation.
- `docs/Search_Problem.pdf`: classroom problem definition.

This ZIP contains everything needed for this project; it does not import the puzzle or previous labs.


## New maps and speed scenarios

Maps 1–5 remain available, with mixed authored speeds instead of uniformly fast outer edges. New maps:

6. Diagonal Downtown
7. University Quarter
8. Riverside Exchange
9. Hilltown Switchbacks
10. Central Station
11. Offset Junctions
12. Inner City Maze

New destinations are inside the network. Their designated incoming approach is stated in the map description. Outgoing one-way streets at G cannot be used backwards as shortcuts. Diagonal intersections are connected only at labelled junctions; merely crossing road drawings is not a legal turn. Each road's direction is shown by arrows or a two-way dashed centre line.

**Randomise speeds** chooses a fresh seed and assigns an independent integer speed to every physical road, using the minimum and maximum values. **Apply seed** reproduces those speeds on the same map. The allowed range is 5–130 km/h; equal minimum/maximum values assign a constant speed. Both directions of a two-way road share its physical-road speed.

**Restore map speeds** restores the authored scenario. **Reset** resets the journey while preserving current speeds, so you can compare multiple algorithms on identical traffic. Changing maps loads that map's authored speeds.

Click a road, enter a value under **Selected road speed**, and choose **Update road** for a targeted change. Any speed change invalidates the old plan and resets the car to S. The model rebuilds both directed-arc costs and the maximum-speed heuristic; A* remains admissible and consistent for the new scenario. These are fixed average speeds for a run, not time-dependent live traffic.

Road colours indicate speed: red below 25 km/h, amber below 45, green at 45 or above. Enable **Show speeds** to label roads in km/h; exact road data is always available by clicking. Candidate and solution highlights temporarily override the traffic colours.

Suggested experiment: choose Diagonal Downtown and seed 42, plan with A*, note the route and time, then reset and compare UCS. Apply another seed and plan again. The fastest route may legitimately use outer roads in some scenarios, but those roads no longer have a blanket speed advantage. Tests verify multiple optimal routes across seeds on every new map.
