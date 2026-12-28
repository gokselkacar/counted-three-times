# Counted Three Times

I tested AI-written SQL, code for asking a database questions.

![Order 324 appears as one receipt and two violet copies. The SQL's total is $28.50. The right total is $9.50.](page/share-counted-three-times.png)

I asked for the total value of all paid orders with at least 3 items each. Qwen4 wrote a query, a request to a database in SQL. It counted a $9.50 order three times and returned $28.50. On the first set of orders, the same query had returned the right total of $6.00.

I gave three AI models the same 12 questions about fictional orders. This project includes all 36 saved answers and the programs I used to check them.

**My part.** I reviewed the first examples and approved a test with 12 new questions and three AI models. I chose the design and the name. I direct the AI agents that built the page, ran the test and counted the results.

## What I found

The query matches each receipt line to its order, then adds the full order value once per line. The $9.50 order had four items on three lines. In the first set, only one order qualified. All 3 pens were on one line, so the query counted $6.00 once. The mistake was there from the start.

The order records held enough information to answer 8 questions. I tested the three models' 24 queries for those questions on three sets of orders. Five queries were wrong. Checking only the first set would have missed three of those five mistakes. One right total can hide a mistake, so test with different kinds of orders.

| Model | Correct answers with enough information | Correctly identified missing information | Wrong answers that passed on the first set |
| --- | ---: | ---: | --- |
| Qwen3.5 4B | 4 of 8 | 2 of 4 | Questions 1 and 10 |
| Qwen4 35B A3B | 7 of 8 | 4 of 4 | Question 12 |
| DeepSeek V4.1 Flash 1214 | 8 of 8 | 4 of 4 | None |

The other four questions each needed a fact the orders didn't include. The right answer was to say which fact was missing.

Later, I ran those 24 queries on 3,000 random sets of fictional orders. All 19 queries that passed the original test were right on every set. The query that counted the $9.50 order three times was right on 112 of the 3,000 sets.

## Run it yourself

You need Python 3.11 or later. The commands below need no extra software, run offline and make no calls to AI models. Run them from this folder.

```sh
python3 -B evaluation/replay.py
python3 -B evaluation/random_orders.py
python3 -B -m unittest discover -s tests
python3 -B -m unittest discover -s examples
python3 -B page/build.py
```

The first command replays the 36 saved answers and checks every score. The second checks the 24 queries on 3,000 random sets of orders. It takes a few seconds. The next two run tests. The last builds the page.

You should get the same files that are already here. Open `page/index.html` in a browser. It needs no server.

- `evaluation/` holds the questions, the orders, the saved answers, the scores and the replay. Its [README](evaluation/README.md) explains the method. The files there call the three sets of orders A, B and C. The page calls them "One line, 3 pens", "Several orders" and "One order, three lines".
- `examples/` holds five separate examples of totals that go wrong. They are not part of the AI test.
- `page/` holds the page and its source. Only `share_image.py`, which draws the picture above, also needs Playwright and Google Chrome.

## What it does not prove

- Each model had one attempt at each question, with reasoning switched off. Another attempt or another setting could go differently.
- The two Qwen models ran on a local computer in a compressed format. DeepSeek ran on a hosted service.
- Twelve questions are too few to rank these models in general.
- Passing three small sets, or 3,000 random ones, does not prove a query right for all data.
- AI reviewers judged the explanations. No person graded the answers. The reviews agreed with the calculated results, so they changed no score.
- The page replays saved results. Your browser runs neither SQL nor an AI model.

## Live page

[gokselkacar.github.io/how-i-work/counted-three-times](https://gokselkacar.github.io/how-i-work/counted-three-times/)
