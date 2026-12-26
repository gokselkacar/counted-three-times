# The evaluation behind Counted Three Times

I asked AI models to write SQL queries, instructions for getting answers from a database of fictional orders. Question 12 asks for one total across all paid orders containing at least three units each. Qwen4's query gets the right answer, $6.00, on dataset A. But it counts an order's full value once for every item line. On dataset B it returns three numbers instead of one. On C it triples the correct total. The page calls A "One line, 3 pens", B "Several orders" and C "One order, three lines", after the orders that match this question.

## Reproduce the result

In a terminal inside this folder, run `python3 -B replay.py`. Use Python 3.11 or later with its standard SQLite module. The script creates temporary databases in memory. With Python and SQLite in place, you need no extra software, internet access, account, key or model. It checks the file hashes before replaying the saved SQL.

Of the 36 saved answers, 26 contain SQL queries and 10 decline to answer. The first pass runs each query on each of the three datasets. Of those 78 runs, 75 returned results and 3 produced errors. A result can still be wrong. The script records syntax and column errors as outcomes. A second pass reverses the input rows.

The script compares the values returned, their data types and the shape of the results. For question 12 it also checks how many groups the query returns and the values in each group. It ignores the exact wording of SQL errors and the order of groups where SQL specifies no order.

## Where the extra money came from

| Order in B | Units qualify | Item lines | Count once | Joined contribution |
| --- | --- | ---: | ---: | ---: |
| 211 | Yes | 3 | $8.25 | $24.75 |
| 212 | Yes | 2 | $8.25 | $16.50 |
| 213 | Yes | 1 | $19.00 | $19.00 |

The correct total for B is $35.50. When the query matches orders to their item lines, order 211 appears three times. Its $8.25 becomes $24.75. The query also returns separate groups instead of one total. Removing duplicates by dollar amount would collapse two different $8.25 orders. Count each order ID once.

## Beyond three small sets

After the original test, I checked whether the saved queries still worked on 3,000 random sets of fictional orders. All 19 queries that passed the original test were right on every set. Qwen4's query for question 12 was right on only 112 of the 3,000 sets. Even passing every set cannot prove a query is right for all data.

`python3 -B random_orders.py` repeats this check using the 24 saved queries for answerable questions. It leaves out the two queries for questions the data could not answer. No model was called again.

## Recount the decisions

| Model | Correct SQL | Justified declines | Errors that dataset A alone missed |
| --- | ---: | ---: | --- |
| Qwen3.5 4B | 4/8 | 2/4 | 01, 10 |
| Qwen4 35B A3B | 7/8 | 4/4 | 12 |
| DeepSeek V4.1 Flash 1214 | 8/8 | 4/4 | None |

For **Correct SQL**, the query must return the right value as a single integer (a whole number) in the requested unit on all three datasets. The calculation and explanation must also be sound. A **justified decline** names the missing fact and gives neither SQL nor a unit.

Question 02 asks about delivery. The database records when customers placed orders, but it has no arrival times. One saved query tries to compare the order times with the current time. SQLite ends up comparing a number with text, so the condition is always true. The query counts every paid order without establishing whether any arrived.

I tested 12 questions about fictional orders. The five handwritten examples on the page come from `examples/proof.py` and are separate from the test. Each model saw one question at a time, the database structure (the schema) and the meaning of each field. I hid the order records and reference answers. I told the models to decline if a fact was missing. The exact instruction is in [task.json](task.json).

Each model had one attempt per question. I set temperature to zero, used seed 317, limited each response to 640 tokens and switched reasoning off. The two Qwen models ran locally as compressed nvfp4 builds. DeepSeek ran on a hosted service at fp8. This small study does not establish a general model ranking.

AI reviewers assessed the answers in two batches, one for the original model and one for the two later models. They saw the questions, the schema, the field definitions and the responses. I hid the model names, the order records, the answer key and the checker's results. No human ratings enter the scores.

The replay recalculates the numbers from the order records. For judgments about meaning and explanations, it uses the saved AI reviews. It cannot independently repeat those judgments. The reviews agreed with the calculated results on all 36 answers, so they changed no score.

## Inspect the evidence

- [Task and questions](task.json) and [fictional order rows](orders.json) contain the inputs. Rows follow the schema column order.
- [Saved responses](responses.json) contains the exact text each model returned. [Reviews](reviews.json) contains the separate AI assessments.
- [Reference](reference.json) gives contributions by order, with missing facts for unanswerable questions. [Recorded results](recorded.json) includes scores and individual outcomes.
- [Cases](cases.py) builds the three datasets. [Reference arithmetic](reference.py) computes the key without SQL. [Evaluator](evaluate.py) executes the saved queries. [Counts](counts.py) aggregates decisions. [Replay](replay.py) checks the results and traces question 12.
- [SHA256SUMS](SHA256SUMS) records file hashes.
- [Random orders](random_orders.py) runs the later check and writes [its counts](random_orders.json).

The query limits in `evaluate.py` protect a local test. They are not a security boundary for a public service. They also refuse `COUNT(*)` over a `WITH` query, which is valid SQL. None of the 26 recorded queries used it.
