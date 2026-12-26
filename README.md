# Be random

Put nine cards in a row, ace to nine, where your friend can't see them. The first four are yours, the other five are theirs. Ask for random digits. Whoever has the card gets the point, then the card goes to the end of the row. After 20 digits you're ahead of nine people out of ten.

[Play it](https://channelminusone.github.io/random/), but there you're the friend.

## The cards against 835 people

Angelike and Musch asked people for 200 random digits from 1 to 9. 835 of them said afterwards that they had taken it seriously. We played the first 20 digits of every one of them.

| the first four cards against | digits on your side | rounds you win |
|---|---:|---:|
| all 835 | 72.7% | 92.0% |
| the 418 we didn't use to settle on four cards | 71.6% | 89.7% |
| 80 people of another study, numbers 1 to 10, ten cards | 64.0% | 88.8% |
| 830 sequences of true random digits | 44.4% | 24.6% |

Why it works: the front card is always the digit that hasn't come for the longest, and that is where people go next.

| place in the row | 1st | 2nd | 3rd | 4th | 5th | 6th | 7th | 8th | 9th |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| people | 23.0% | 19.9% | 16.6% | 13.3% | 9.6% | 6.2% | 3.9% | 2.9% | 4.5% |
| random digits | 11.1% | 11.1% | 11.0% | 11.0% | 11.3% | 11.0% | 11.2% | 11.2% | 11.1% |

## A neural net does hardly better

We came to this from [burnout](https://github.com/ChannelMinusOne/burnout), where a small net read 100 million digits of π and never beat chance. Could a new one, with the same settings, guess people?

For each of ten groups of people a new net learned from the other nine and then guessed all 200 digits of everyone in the group, each from the ones before it.

| | right |
|---|---:|
| the net, on people it has never seen | 24.5% (24.0 to 25.1) |
| always the front card | 23.0% (22.5 to 23.5) |
| a table of which digit follows which | 15.1% |
| the last digit plus one | 12.0% |
| the net, trained and tested on true random digits | 11.2% |
| chance | 11.1% |

It beats chance on 825 of the 835. The easiest person gave away 184 of 200 digits, the hardest one. It doesn't get better as it goes on with someone.

With the same bet as the cards, four digits of its choice against five over the first 20, the net beats 778 of the 835 people. The cards beat 768. The net has 64,266 numbers in it, the row has nine cards.

| the net looks back | 1 digit | 2 | 4 | 8 | 16 | 24 |
|---|---:|---:|---:|---:|---:|---:|
| right | 14.7% | 19.3% | 23.7% | 25.8% | 24.7% | 24.5% |

Eight digits are enough. We had written down 24 as the main measure, so that is the one we quote.

We had expected 19% for the net and 16% for the front card. [Everything we wrote down before the runs](PROTOCOL.md).

## Run it

```
python cards.py data.csv true_random_sequences.csv
python check.py data.csv rng_sequences.csv
python people.py data.csv
python people.py data.csv --chance true_random_sequences.csv
python people.py data.csv --sees 8
python people.py data.csv --rules
python people.py data.csv --page 6 net.bin
```

`data.csv` and `true_random_sequences.csv` are at [osf.io/xwzup](https://osf.io/xwzup), `rng_sequences.csv` at [osf.io/nyxqg](https://osf.io/nyxqg). Only numpy is needed. [`fast/step.c`](fast/step.c) does the same sums faster once it is compiled.

- [results](results): the numbers behind the tables. The nets ran on GitHub's machines, [where the logs are](https://github.com/ChannelMinusOne/random/actions/runs/51891035634). Our first run, on our own machine, got 40,942 of the 167,000 digits right, this one 40,929. The sums are rounded a little differently there.
- `net.bin`: the net on the page. It learned from all 835, in six passes, the median of the ten nets above rounded up. `net.js` runs it.

## What this doesn't show

- That it works on digits said out loud. The 835 clicked theirs on a keypad, one every 1.5 seconds.
- That it works on everyone. 43 of the 835 beat the cards and 24 drew.
- That it works twice. Someone who knows the rule can say the same digit every time and win.

## Before us

- Angelike and Musch, [A Comparative Evaluation of Measures to Assess Randomness in Human-Generated Sequences](https://osf.io/xwzup), 2024, CC BY 4.0. The digits are theirs.
- Angelike and Musch, [An improved modeling approach to investigate biases in human random number generation](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0324870), 2025. Their model weighs repeats, distance and how long a digit has been away. Fitted to each person it calls 26.5% of the digits. It also has the history: that people drift back to numbers they haven't used has been known since the 1990s.
- Schulz et al., [Analysing Humanly Generated Random Number Sequences](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0041531), 2012, got 27% by learning from one sequence of a person and guessing another one of the same person.
- D. W. Hagelbarger and Claude Shannon built machines in the 1950s that played matching pennies against people. Hagelbarger's won 5,218 of 9,795 plays (SEER, IRE Transactions on Electronic Computers, 1956; the count as given in [this paper](https://arxiv.org/abs/1909.12701)).

Channel −1 · [@ChannelMinusOne](https://x.com/ChannelMinusOne) · code under the MIT license
