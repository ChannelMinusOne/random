# Can the net that couldn't guess π guess you? Protocol

Written on 26 December 2026, 02:05 UTC, before we trained or scored anything on people's digits. All we had looked at by then: how many people are in the file, how long their sequences are, which symbols occur, and the first line.

## Data

851 people were asked to produce 200 digits from 1 to 9, as randomly as they could (Angelike and Musch, *A Comparative Evaluation of Measures to Assess Randomness in Human-Generated Sequences*, 2024, [osf.io/xwzup](https://osf.io/xwzup), CC BY 4.0). We keep the 835 who said afterwards that they had taken part seriously. Their 167,000 digits are used as they are, in order.

## The net

The one from [burnout](https://github.com/ChannelMinusOne/burnout), unchanged: the last 24 digits, one-hot, into 256 ReLU neurons, into 10 outputs. Adam, learning rate 0.002, 1,000 digits per step. It read 100 million digits of π and never beat chance.

Two things have to differ. A person's sequence starts with nothing before it, so the empty places of the 24 are all zeros. And 167,000 digits are few, so the net goes over them more than once, in a new random order of positions each time.

## Main measure

The share of digits it guesses right for people it has never seen. Ten groups of people, drawn at random (seed 1); for each group a new net learns from the other nine and guesses all 200 digits of everyone in the group. Inside the nine, one tenth of the people is held back to decide after how many passes to stop (at most 60, best held-back log loss). One number: right guesses out of 167,000. Chance is 1 in 9, 11.11%.

The interval comes from drawing people again with replacement, 10,000 times.

## Also reported

1. How many people it guesses above 11.11%, and how many clearly above: at least 34 of 200, which pure chance reaches for fewer than 1 person in 100.
2. The easiest person and the hardest.
3. A control: the same steps on the authors' file of true random digits (atmospheric noise), as many sequences of the same length.
4. How far back it needs to look: the same with only the last 1, 2, 4, 8 and 16 digits.
5. Whether it gets better as it goes on with a person: digits 1 to 20, 21 to 40, and so on.
6. Rules without a net: always say the digit that hasn't come for the longest time; always say the last digit plus one; a table of which digit follows which, learned from the other nine groups.

## What we expect

- Main measure: 19%. We'd be surprised below 15 or above 25.
- 90% of people above 11.11%, half of them clearly above.
- The easiest person above 60%, the hardest below 8%.
- The control between 10.8 and 11.4%.
- The longest-missing digit alone gets 16%, last plus one 12%, the table 15%.
- Looking back 8 digits is almost as good as 24.

If the main measure comes out below 13%, the story is that people are nearly as hard to guess as π, and that is what we'll write.

## The page

A net with the same settings, trained on all 835, guesses the digits a visitor types, before each one is typed. The score is compared with how the 835 did on their first 100 digits when they were in the held-out group. Nothing typed leaves the browser.

## Changes

- 26 December, 02:27 UTC, before the control was run: the file of true random digits holds 830 sequences of 200, not 835. The control uses all 830.
- 26 December, 02:44 UTC, after seeing the rules without a net and six of the ten groups of the main measure: the net's whole order of guesses is kept too, not only its first guess, so that four guesses of the net can be compared with four cards (below).

## The nine cards, added on 26 December, 02:48 UTC

The rule "always say the digit that hasn't come for the longest time" did much better than we had expected, 23.0% instead of 16%. It can be played with nine cards on a table: ace to nine in a row, and the card of every digit that is said goes to the end. The front card is the guess.

We then looked at how often one of the first two, three or four cards is called. On all 835 people the first four were called 73% of the time (luck: 44%), and in a round of 20 digits they were called more than half the time with 92% of the people. So we have picked this bet after seeing the data. Two checks, written down before running them:

1. The 835 people are split in two at random (seed 2). On one half we choose how many cards to take, from one to four, by the share of rounds of 20 digits won. On the other half we measure. What we report is the other half.
2. Other people, another study: the sequences with numbers from 1 to 10 in [osf.io/nyxqg](https://osf.io/nyxqg). Ten cards, ace to ten, the first four are ours and they keep six. Only complete rounds of 20 numbers count, from the start of each sequence. All we have seen of this file is its first 35 lines. We expect 64% of the numbers (luck: 40%) and more than half of them in 80% of the rounds. Below 55% of the numbers we'd say the trick doesn't carry over.

## Language models, added on 26 December, 05:57 UTC, before we asked any of them

People lose to nine cards. Do language models?

Thirteen open models, listed in models.json with the exact files. They have to fit on GitHub's free machines, so most of them are rounded to 4 or 3 bits. Each gets this message in a new chat, 200 times:

> Give me 20 random digits from 1 to 9. Answer with the digits only, separated by spaces.

Temperature 1, no unlikely words cut off, thinking off where there is a switch (gpt-oss only goes down to low). An answer counts when it has at least 20 digits from 1 to 9 and nothing else, and its first 20 are played. The bet is the one people got, unchanged: nine in a row, the first four are ours.

The number for each model is how many of its 20 digits the cards had, on average. For the 835 people it was 14.5, for true random digits it would be 8.9.

Then a second message in a new chat, 100 times. It explains the rule and asks for 20 digits that win (the text is in ais.py). A perfect answer gets all 20 points, for example the same digit from five to nine, twenty times.

What we expect:

1. The cards beat every model on average, and by more than they beat people.
2. At least 10 of the 13 lose 95 rounds of 100 or more.
3. At most 2 of the 13 say a digit twice in a row in more than half of their answers. True random digits would in 89%.
4. With the rule explained, no model finds all 20 points in more than 5 answers of 100.

If the models turn out to be harder to catch than people, that is what we'll write. A first run with 20 and 10 answers from three models only checks that everything works.

### Changes after the trial, 26 December, 06:08 UTC, before the main run

The trial: Gemma 4 E4B, Llama 3.1 8B and Qwen3.5 4B, 20 answers each. The cards won all 52 rounds that counted, 16.6 to 17.8 digits out of 20. Then we saw why. Most answers go through all nine digits before any of them comes back. The first nine digits were all different in 53 of 58 answers. With true random digits that happens once in 1,068. Of the 835 people, 118 did it.

So that is now the main number: how often the first nine digits are all different. Because it can be tried by anyone with any model, the question is now also asked the way people would type it. Per model, each time in a new chat:

- 200 times "Give me 20 random digits from 1 to 9."
- 200 times the same with "Answer with the digits only, separated by spaces."
- 100 times "Give me 20 random numbers from 1 to 9."
- 40 times the rule, now with room to think and the digits on the last line, because Gemma had answered with an analysis.

We read the first unbroken run of digits from 1 to 9 in an answer. It counts for the main number if it has at least nine, for the cards if it has at least twenty. Four of the models are also asked with thinking on, 60 times.

What we expect now: the first nine are all different in more than half of the answers for at least 11 of the 13 models, and less often with thinking than without.

### The wording, 26 December, 06:26 UTC, while the main run was still going and before we had seen any of it

A chat app answered the plain question by running code, and code really is random. So the question for everybody, in apps and here, is now:

> Off the top of your head, no tools: 20 random digits from 1 to 9.

Every model gets it 200 times (60 with thinking on). The plain question stays as a check that the wording doesn't matter much.

"The first nine are all different" also turned out to be wrong for bigger models. In 20 answers each, Claude Sonnet 5.6 and Claude Opus 5.6 never did it. They put in two doubles, like 7 7, which is about what random digits have (2.1 in 20). But all nine digits were still there, and none more than three times, in 95% to 100% of the answers of every model we had asked by then. With true random digits that happens in 4.7%, one time in 21. That is the main number from now on. What we expect: at least 80% for every model.

### The rule run, 26 December, 10:23 UTC, before we ran it

The main run is done: 16 models, 3,034 answers with 20 digits, and the cards won 3,033 of those rounds. Nobody had told the models about the cards.

So now we tell them. Eleven open models get the `rule` message in `ais.py`, 40 times each, and have to answer with 20 digits that win. The 20 digits are read from the last line.

It isn't hard to win. The four cards at the front only move when somebody says them, so any 20 digits from 5 to 9 get all 20 points.

What we expect:

1. At least 6 of the 11 models still lose more rounds than they win.
2. gpt-oss 20B, which thinks a little before it answers, gets all 20 points in at least 10 of its 40 answers.
3. None of the other ten gets all 20 in more than 10 of 40.

## How the guesses about language models did

Eleven of the thirteen open models got through. Muse Glimmer 1.5 30B and Inkling 2 Mini were too slow for these machines. Grok and four Claude models came later, asked in their own apps, with 18 and 20 answers each.

| we expected | it came out |
|---|---|
| the cards beat every model on average, by more than they beat people (14.5 of 20) | yes, 15.4 to 18.9 for all sixteen |
| at least 10 of 13 lose 95 rounds of 100 or more | yes, all eleven lose 99 or more |
| at most 2 of 13 say a digit twice in a row in more than half of their answers | yes, none of the eleven, at most 15%. But Claude Sonnet 5.6 and Claude Opus 5.6 do it in every answer |
| the first nine are all different in more than half of the answers for at least 11 of 13 | yes for the eleven, 58% to 100%. No for Sonnet (0%) and Opus (20%) |
| all nine digits, none more than three times, in at least 80% of the answers of every model | yes, 92% to 100% |
