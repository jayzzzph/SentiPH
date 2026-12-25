# Labeling guide: complaint themes

> **Status: not used.** The hand labeling was skipped, so the themes were grouped by keyword rules and not checked by hand. This guide is kept for the theme definitions.

You have 100 reviews with 1 or 2 stars. Read each one and write its theme codes in the **themes** column.

## How to fill it in
- Write the codes exactly as shown below. Capital or small letters both work.
- A review can have **more than one theme**. Separate codes with a comma: `LOGIN, SUPPORT`
- Label only what the review **says**. Don't guess the cause.
- Every row needs at least one code. If nothing fits, use `OTHER` or `NONE`.
- Use **notes** for anything you were unsure about. It's optional.
- Don't change the `number`, `app` or `review` columns.
- Please don't look at `ml/themes.py` until you finish. Your labels should be independent.

## The codes

| Code | Use it when the reviewer says... | Made-up example |
|---|---|---|
| `LOGIN` | They can't open or get into the app or account, or have password or MPIN trouble | "Hindi ko mabuksan ang account ko" |
| `CRASH_BUG` | The app closes by itself, freezes, is slow, shows errors, has connection problems or is under maintenance | "Laging nag-e-error, ang bagal" |
| `UPDATE_DEVICE` | An update, installation, phone model or "device not secure" warning causes the problem | "Won't work on my phone after the update" |
| `VERIFY` | Registering, ID checks, face scans or getting verified is a problem | "Ayaw tanggapin ang ID ko" |
| `OTP_CODE` | A one-time code doesn't arrive or doesn't work | "Walang dumadating na OTP" |
| `MISSING_MONEY` | Money is gone, was deducted or charged without permission, or they mention theft or a scam | "Nabawasan ang balance ko" |
| `PAYMENT_FAIL` | Sending, receiving, cash-in, cash-out, load or paying fails or is delayed | "Transfer still pending after 2 days" |
| `RESTRICTED` | The account or money is blocked, on hold, suspended or restricted | "They restricted my account" |
| `SUPPORT` | Customer service, chatbots or tickets are unhelpful or don't reply | "Puro bot lang ang sumasagot" |
| `FEES_PRICES` | Fees, fares, interest or prices are too high or unfair | "Ang mahal ng fee" |
| `PROMO_REWARDS` | Vouchers, promos, rewards, ads or notifications are a problem | "Too many ads" |
| `LOAN_CREDIT` | Loans, credit limits, credit scores or debt collection are a problem | "My loan was rejected for no reason" |
| `DRIVER_RIDER` | **Grab only.** A driver or rider behaved badly | "The driver was rude" |
| `ORDER_BOOKING` | **Grab only.** An order or ride was late, wrong, cancelled or hard to book, or the map was wrong | "Waited an hour, then it was cancelled" |
| `OTHER` | There is a clear complaint, but no code above fits | "I want dark mode" |
| `NONE` | No specific reason is given | "Bad app" / "Pangit" |

## Tricky cases
- **"I can't open my GCash"**: use `LOGIN`. Add `CRASH_BUG` only if it also says the app closes, freezes or shows an error.
- **"No OTP, so I can't log in"**: use both `OTP_CODE` and `LOGIN`.
- **"My account is on hold and my money is stuck"**: use `RESTRICTED`. Add `MISSING_MONEY` only if money was taken or disappeared.
- **"I sent money but it never arrived"**: use `PAYMENT_FAIL`. Add `MISSING_MONEY` if they say the money is gone or was deducted.
- **A driver cancelled**: use `ORDER_BOOKING`. Add `DRIVER_RIDER` if they complain about how the driver behaved.
- **`OTHER` and `NONE`** are used alone, never with another code.
- `[name]`, `[number]` and similar marks replaced personal details. Ignore them.
