Implement `plan(priorities, dependencies)` in `src/jobs.py`. `priorities` maps each job to a
number, lower runs first; `dependencies` is a list of `(before, after)` pairs. Return every job
in an order that respects the dependencies, choosing at each step, among the jobs whose
dependencies are done, the one with the lowest priority and then the name that sorts first. A
dependency that names an unknown job raises `ValueError`. When the dependencies form a cycle,
raise `CycleError` whose `blocked` attribute is the sorted list of jobs that could not be
planned.
