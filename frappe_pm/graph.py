"""Pure-Python graph helpers (no Frappe import, so they unit-test without a site)."""


def has_cycle(edges, start):
    """edges: {task: [deps]}; True if a path from start leads back to start."""
    seen, stack = set(), list(edges.get(start, []))
    while stack:
        cur = stack.pop()
        if cur == start:
            return True
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(edges.get(cur, []))
    return False


def _topo(tasks):
    """Topological order of {name: {"deps": [(dep, lag)]}}; deps outside tasks are ignored."""
    order, state = [], {}

    def visit(n):
        if state.get(n):
            return
        state[n] = 1
        for dep, _lag in tasks[n]["deps"]:
            if dep in tasks:
                visit(dep)
        order.append(n)

    for n in tasks:
        visit(n)
    return order


def critical_path(tasks):
    """Critical path method over finish-to-start links.

    tasks: {name: {"duration": int days >= 1, "deps": [(dep_name, lag_days)]}}
    Returns {name: slack_days}; tasks with slack 0 form the critical path.
    """
    order = _topo(tasks)
    es, ef = {}, {}
    for n in order:
        es[n] = max([ef[d] + lag for d, lag in tasks[n]["deps"] if d in tasks] + [0])
        ef[n] = es[n] + tasks[n]["duration"]
    end = max(ef.values(), default=0)
    succ = {n: [] for n in tasks}
    for n in tasks:
        for d, lag in tasks[n]["deps"]:
            if d in tasks:
                succ[d].append((n, lag))
    ls, lf = {}, {}
    for n in reversed(order):
        lf[n] = min([ls[s] - lag for s, lag in succ[n]] + [end])
        ls[n] = lf[n] - tasks[n]["duration"]
    return {n: ls[n] - es[n] for n in tasks}


def forward_schedule(tasks):
    """Push start days later so each task starts after its finish-to-start predecessors.

    tasks: {name: {"start": int day, "duration": int >= 1, "deps": [(dep_name, lag_days)]}}
    Returns {name: new_start} for tasks that moved (never moves anything earlier).
    """
    start = {n: t["start"] for n, t in tasks.items()}
    moved = {}
    for n in _topo(tasks):
        need = max(
            [start[d] + tasks[d]["duration"] + lag for d, lag in tasks[n]["deps"] if d in tasks] + [start[n]]
        )
        if need > start[n]:
            start[n] = moved[n] = need
    return moved
