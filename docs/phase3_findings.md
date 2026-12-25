# Phase 3 findings

> **Themes were grouped by keyword rules and not checked by hand.** Treat every theme count as an estimate.

Data: Google Play reviews, Oct 25 to Nov 21 and Dec 1 to 23, 2026. Nov 22 to 30 is excluded for every app because Maya's reviews are missing on those dates.

![Weekly share of 1-2 star reviews](../reports/weekly_trend.png)

## Top 5 complaint themes

Percentages are shares of each app's 1-2 star reviews, with 95% confidence intervals. A review can have several themes, so they do not add up to 100%. Examples are reworded and shortened so the writers cannot be found.

### GCash

4,411 low-star reviews. No theme was found in 26.0%.

| Theme | Reviews | Share (95% CI) | Examples |
|---|---|---|---|
| Crashes, errors and slowness | 1,272 | 28.8% (27.4-30.4) | "The app is laggy and shows an error whatever I do."<br>"It keeps stopping ever since I updated it." |
| Can't open the app or log in | 857 | 19.4% (18.2-20.8) | "Out of nowhere, it stopped letting me in."<br>"Changing the MPIN fails and I just get a busy-system notice." |
| Registration and ID checks | 588 | 13.3% (12.3-14.4) | "Rejected five times, even with several government IDs."<br>"The face scan failed though I followed every step." |
| Update or phone problems | 416 | 9.4% (8.0-11.0) | "It always asks for an update, so it's hard to open."<br>"It says my phone isn't secure each time I need it." |
| One-time codes | 385 | 8.7% (7.6-10.0) | "Two days now and still no OTP."<br>"The code never arrives, even after I did every step." |

Counted separately:

- Missing money or unapproved charges: 237 (5.4%, 4.6-6.1)
- "Scam" or theft claims with no details: 40 (0.9%, 0.7-1.2)

### Maya

920 low-star reviews. No theme was found in 22.5%.

| Theme | Reviews | Share (95% CI) | Examples |
|---|---|---|---|
| Can't open the app or log in | 244 | 26.5% (23.4-29.9) | "Locked out for nearly two weeks by error 1119."<br>"It won't log me in even with the right password." |
| Crashes, errors and slowness | 174 | 18.9% (17.1-21.0) | "It loads so long that I have to force it closed."<br>"Crashing is constant, whatever I do with it." |
| Customer support | 171 | 18.6% (15.8-21.3) | "The AI assistant can't help with my problem."<br>"I can't reach customer service and my money is inside." |
| One-time codes | 83 | 9.0% (7.1-11.1) | "I like it, though codes take far too long to come."<br>"Locked out, since the code never gets sent." |
| Accounts blocked or on hold | 75 | 8.2% (5.2-11.8) | "My account was restricted with no warning."<br>"Restricted for weeks and I did nothing wrong." |

Counted separately:

- Missing money or unapproved charges: 44 (4.8%, 3.5-6.2)
- "Scam" or theft claims with no details: 17 (1.8%, 0.9-3.0)

### Grab (all countries): context only, not ranked against the others

1,248 low-star reviews. No theme was found in 26.9%.

| Theme | Reviews | Share (95% CI) | Examples |
|---|---|---|---|
| Orders, rides and maps | 531 | 42.5% (39.1-45.9) | "Over an hour's wait, then my food order was cancelled."<br>"They billed me as a no-show when it was the driver who didn't turn up." |
| Customer support | 250 | 20.0% (17.3-22.8) | "The help bot is terrible; bring back real agents."<br>"Support took about three weeks to answer." |
| Driver or rider behaviour | 192 | 15.4% (13.2-17.6) | "Bookings get dropped by drivers right before pickup."<br>"Five drivers in a row cancelled on me." |
| Promos, ads and notifications | 122 | 9.8% (8.0-11.7) | "My voucher won't work on orders that should qualify."<br>"The monthly voucher was suddenly removed." |
| Fees and prices | 109 | 8.7% (7.1-10.4) | "The extra charge only appeared after I booked."<br>"Fares go up whenever it rains." |

Counted separately:

- Missing money or unapproved charges: 57 (4.6%, 3.4-5.8)
- "Scam" or theft claims with no details: 30 (2.4%, 1.6-3.3)

## Findings

1. **GCash gets a larger share of low ratings than Maya, but the gap was smaller in December.** 48.7% of GCash reviews are 1-2 stars against 32.0% for Maya, a gap of 16.7 points (12.8-20.5). Using December only, it is 8.2 points (3.7-13.0).
2. **For both wallets, many complaints are about getting in.** Login, verification, one-time codes or blocked accounts appear in 38.9% (37.3-40.7) of GCash's low-star reviews and 43.9% (39.4-48.9) of Maya's. Tested directly, Maya's share is 5.0 points higher (0.6-9.8), but December alone shows no clear difference (4.6, -2.3 to 12.1). The gap is small and the themes are unchecked, so this does not show that one app is worse.
3. **Complaints about blocked Maya accounts rose.** They went from 17 of 448 low-star reviews (3.8%) before the missing dates to 58 of 472 (12.3%) after, up 8.5 points (2.8-14.7). GCash showed no clear change (+0.7, -0.2 to 1.5). The data does not show why. This was noticed while exploring, so it needs checking on new data.

## Recommendations

- **GCash:** fix crashes and errors first, then make failed ID and face checks say exactly what went wrong and what to do next.
- **Maya:** tell restricted users the reason, the next step and the expected wait, and give them a direct route to a person.
- **Grab (all countries):** give people whose order or ride was late or cancelled a quick route to a refund and a human agent.

## Frozen model on newer reviews

The Phase 2 model was not retrained. On 6,902 newer English reviews, none with text from the old data, it scored **0.580 macro-F1** (0.569-0.592) and **79.6% accuracy**.

| Model | Macro-F1 (95% CI) | Accuracy | F1 negative / neutral / positive |
|---|---|---|---|
| Majority class | 0.252 (0.248-0.255) | 60.6% | 0.75 / 0.00 / 0.00 |
| VADER | 0.488 (0.478-0.498) | 60.1% | 0.68 / 0.10 / 0.69 |
| Frozen hybrid | 0.580 (0.569-0.592) | 79.6% | 0.85 / 0.09 / 0.80 |

## Limitations

- **Reviewers are not all users.** These are people who chose to write a review, so the results do not show how common a problem is among all customers.
- **Themes are unchecked.** They were grouped by keyword rules and not checked by hand. About a quarter of low-star reviews matched no theme, and some matches are wrong. For example, "robot" can count as "rob".
- **Languages are uneven.** The rules cover English and Tagalog best. Other languages, common in Grab reviews, are more likely to be missed.
- **Missing dates.** Maya has almost no reviews from Nov 22 to 30, and the days on each side are partly missing. The reason is unknown.
- **Grab covers all countries.** Google Play does not show where a reviewer is.
- **Google's feed may be incomplete.** Paging was not cut off, but sampling on Google's side cannot be ruled out.
- **Star ratings are imperfect labels.** Some people write a complaint and give 5 stars.
- **Neutral does not work.** The model found only 31 of 387 neutral reviews in the newer data.
