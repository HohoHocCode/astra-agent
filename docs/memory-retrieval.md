# Selecting an experience

Astra accepts at most three suggestions with a combined serialized size of
2,048 bytes. A suggestion can only change a choice already legal in the
current plan. Retrieval, application and final verification are separate.

| Suggestion | Required evidence and current check |
| --- | --- |
| `prefer_candidate` | A previously rejected route followed by a verified recovery. Match project, full snapshot and goal. The surviving candidate must exist among the current choices. |
| `prefer_symbol` | A scope read hit the byte limit and a symbol read recovered. The module must still exceed the tool byte cap. |

Matching strategy rows pass eligibility and symbol checks before ranking.
The score gives 25% to intent, 25% to technical compatibility, up to 20%
to scope, 15% to smoothed successful usage, 10% to capped support and 5%
to age in days. Equal scores use the strategy ID. Equivalent action and
target pairs collapse to the strongest match.

General mode can reuse a symbol preference on the same snapshot for a
related goal of the same intent. If no such size hint was selected, a
derived size rule can occupy a free slot after three independent origins
across at least two projects support it. It has a fixed score of 0.70.
A candidate preference never crosses projects.

The size test uses UTF-8 source bytes alone. A response can overflow due to
serialization even when this test passes. Standard recovery remains available.
The stateless comparison uses the same size test without prior observations.
See [results](memory-results.md) for the cost of each option.
