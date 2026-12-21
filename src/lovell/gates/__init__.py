from lovell.gates import (
    block,
    budget,
    checks,
    citations,
    claims,
    comments,
    figures,
    knowledge,
    prereg,
    scope,
    terms,
    tests,
)

GATES = (
    scope.run,
    budget.run,
    comments.run,
    tests.run,
    checks.run,
    prereg.run,
    claims.run,
    citations.run,
    figures.run,
    terms.run,
    knowledge.run,
    block.run,
)
