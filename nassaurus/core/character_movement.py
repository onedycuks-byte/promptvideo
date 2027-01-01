"""Deterministic grid-based character path planning and timed movement sampling."""
from __future__ import annotations
import heapq
import math
from typing import Any

class CharacterMovementError(ValueError):
    """Invalid movement request or no safe route exists."""

def _v2(value: Any, label: str) -> tuple[float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise CharacterMovementError(f"{label} must be [x, z]")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in value):
        raise CharacterMovementError(f"{label} values must be finite numbers")
    return float(value[0]), float(value[1])

def _valid_number(value: Any, label: str, minimum: float, strict: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise CharacterMovementError(f"{label} must be finite")
    if value <= minimum if strict else value < minimum:
        raise CharacterMovementError(f"{label} must be {'>' if strict else '>='} {minimum}")
    return float(value)

def plan_character_path(
    start: Any, goal: Any, obstacles: list[dict[str, Any]] | None = None,
    actor_radius: float = 0.5, clearance: float = 0.2, grid_step: float = 0.5,
    max_expansions: int = 50000,
) -> dict[str, Any]:
    """Plan an XZ-plane path around circular obstacles with deterministic A*.

    Obstacle entries are {id, position:[x,z], radius}. The actor and obstacles
    are represented by circles. The resulting polyline is not a physics path.
    """
    sx, sz = _v2(start, "start"); gx, gz = _v2(goal, "goal")
    actor_radius = _valid_number(actor_radius, "actor_radius", 0)
    clearance = _valid_number(clearance, "clearance", 0)
    step = _valid_number(grid_step, "grid_step", 0, strict=True)
    if not isinstance(max_expansions, int) or isinstance(max_expansions, bool) or max_expansions <= 0:
        raise CharacterMovementError("max_expansions must be a positive integer")
    if obstacles is None: obstacles = []
    if not isinstance(obstacles, list): raise CharacterMovementError("obstacles must be a list")
    checked, ids = [], set()
    for i, item in enumerate(obstacles):
        if not isinstance(item, dict): raise CharacterMovementError(f"obstacles[{i}] must be an object")
        oid = item.get("id")
        if not isinstance(oid, str) or not oid.strip() or oid in ids: raise CharacterMovementError("obstacle ids must be unique non-empty strings")
        ids.add(oid); position = _v2(item.get("position"), f"{oid}.position")
        radius = _valid_number(item.get("radius", 0.5), f"{oid}.radius", 0)
        checked.append((oid, position, radius))
    def safe(p):
        return all(math.dist(p, center) + 1e-9 >= actor_radius + radius + clearance for _, center, radius in checked)
    if not safe((sx, sz)): raise CharacterMovementError("start position is inside an obstacle clearance zone")
    if not safe((gx, gz)): raise CharacterMovementError("goal position is inside an obstacle clearance zone")
    if math.dist((sx, sz), (gx, gz)) < 1e-9:
        return {"start":[sx,sz],"goal":[gx,gz],"waypoints":[[sx,sz]],"length":0.0,"expanded_nodes":0}
    # Search integer lattice coordinates relative to start. The goal is a virtual
    # endpoint connected to nearby lattice nodes; exact endpoints are preserved.
    origin=(sx,sz)
    def world(node): return (origin[0]+node[0]*step, origin[1]+node[1]*step)
    goal_node=(round((gx-sx)/step), round((gz-sz)/step))
    start_node=(0,0)
    def h(node): return math.dist(world(node),(gx,gz))
    directions=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
    frontier=[(h(start_node),0.0,start_node)]
    costs={start_node:0.0}; came={}; closed=set(); found=None; expanded=0
    while frontier and expanded < max_expansions:
        _, cost, node=heapq.heappop(frontier)
        if node in closed or cost > costs.get(node,float("inf"))+1e-9: continue
        closed.add(node); expanded+=1
        p=world(node)
        if math.dist(p,(gx,gz)) <= step*0.72 and safe((gx,gz)):
            # Ensure the final segment does not cut through a clearance zone.
            if safe(((p[0]+gx)/2,(p[1]+gz)/2)):
                found=node; break
        for dx,dz in directions:
            nxt=(node[0]+dx,node[1]+dz); q=world(nxt)
            if nxt in closed or not safe(q): continue
            if dx and dz and (not safe(world((node[0]+dx,node[1]))) or not safe(world((node[0],node[1]+dz)))): continue
            new=cost+step*(math.sqrt(2) if dx and dz else 1)
            if new+1e-9 < costs.get(nxt,float("inf")):
                costs[nxt]=new; came[nxt]=node
                heapq.heappush(frontier,(new+h(nxt),new,nxt))
    if found is None: raise CharacterMovementError("no safe path found within the search limit")
    nodes=[found]
    while nodes[-1] != start_node: nodes.append(came[nodes[-1]])
    nodes.reverse()
    points=[(sx,sz)]
    points.extend(world(n) for n in nodes[1:])
    # Remove collinear intermediate lattice points.
    compact=[points[0]]
    for i in range(1,len(points)-1):
        a,b,c=compact[-1],points[i],points[i+1]
        if abs((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))>1e-8: compact.append(b)
    compact.append((gx,gz))
    length=sum(math.dist(a,b) for a,b in zip(compact,compact[1:]))
    return {"start":[sx,sz],"goal":[gx,gz],"waypoints":[list(p) for p in compact],
            "length":length,"expanded_nodes":expanded}

def compile_character_movement(path: dict[str, Any], duration_seconds: float, start_time: float = 0.0) -> dict[str, Any]:
    """Create a constant-speed timed movement manifest from a planned path."""
    if not isinstance(path,dict) or not isinstance(path.get("waypoints"),list) or not path["waypoints"]:
        raise CharacterMovementError("path must contain waypoints")
    duration=_valid_number(duration_seconds,"duration_seconds",0,strict=True)
    start=_valid_number(start_time,"start_time",0)
    points=[list(_v2(p,f"waypoints[{i}]")) for i,p in enumerate(path["waypoints"])]
    lengths=[math.dist(a,b) for a,b in zip(points,points[1:])]
    total=sum(lengths)
    if total <= 0: raise CharacterMovementError("movement path must have positive length")
    elapsed=0.0; segments=[]
    for i,(a,b,length) in enumerate(zip(points,points[1:],lengths)):
        segment_duration=duration*length/total
        segments.append({"from":a,"to":b,"start":start+elapsed,"end":start+elapsed+segment_duration})
        elapsed+=segment_duration
    return {"schema":"nassaurus.character-movement.v1","start_time":start,
            "end_time":start+duration,"duration_seconds":duration,"path_length":total,
            "speed":total/duration,"segments":segments}

def sample_character_movement(compiled: dict[str, Any], time_seconds: float) -> dict[str, Any]:
    """Sample world XZ position along a compiled constant-speed path."""
    t=_valid_number(time_seconds,"time_seconds",0)
    segments=compiled.get("segments") if isinstance(compiled,dict) else None
    if not isinstance(segments,list) or not segments: raise CharacterMovementError("compiled movement has no segments")
    if t <= compiled["start_time"]: point=segments[0]["from"]
    elif t >= compiled["end_time"]: point=segments[-1]["to"]
    else:
        segment=next(s for s in segments if s["start"] <= t <= s["end"])
        span=segment["end"]-segment["start"]
        alpha=0.0 if span<=0 else (t-segment["start"])/span
        point=[a+(b-a)*alpha for a,b in zip(segment["from"],segment["to"])]
    return {"time_seconds":t,"position":[float(point[0]),float(point[1])],
            "progress":min(1.0,max(0.0,(t-compiled["start_time"])/compiled["duration_seconds"]))}
