Purpose and scope. This policy guides analysts reviewing merchant risk in the Merchant Risk & Performance Intelligence project. Risk scores and tiers are produced by the analytics layer from SQL and Python calculations. A written brief explains a score; it never changes it. A flag indicates elevated risk and is a reason to investigate. It is not proof of fraud or wrongdoing, and no merchant should be described as fraudulent.

Definition of chargeback. A chargeback is a dispute where a cardholder asks their bank to reverse a payment, and the money is taken back from the merchant. Chargebacks can arrive up to 45 days after the sale. The chargeback rate is chargebacks divided by transactions, measured by the date of the original sale.

Definition of decline. A decline is a payment attempt rejected by the bank. The decline rate is declines divided by all attempts (approved transactions plus declines). A sudden rise in declines can mean card testing by criminals or a broken payment setup at the merchant.

Definition of refund. A refund is money the merchant voluntarily returns to a customer. Unusually high refunds are a weaker risk signal than chargebacks but can point to product quality or service problems.

Definition of peer average. The peer average is the average rate of merchants in the same category. Merchants are compared with category peers because a rate that is normal for online shopping can be alarming for restaurants. The z-score measures how many typical steps a merchant sits above its peer average. A z-score of 3 or more is very unusual.

Definition of change versus own past. This compares the last 90 days with the 180 days before them, using percentage points. A positive change means the merchant is getting worse relative to its own history. A merchant can be high versus peers but stable versus its own past, which suggests a long-standing issue rather than a new one.

Unusual chargeback rate. A chargeback rate of about 3 times the peer average or more, together with an increase versus the merchant's own past, is a strong warning sign. A high rate with no increase suggests a chronic problem. An increase with a rate still near the peer average suggests early deterioration that should be watched.

Minimum evidence rule. Signals based on 5 or more events in the 90-day window are treated as sufficient evidence; signals based on fewer than 5 events are unreliable because one or two cases can swing a rate. When chargebacks or declines in the window are below 5, the brief must state low confidence and recommend monitoring rather than escalation.

Risk tiers. The High tier is the top 5% of merchants by score, the Medium tier is the next 10%, and the rest are Low. Tiers are set by review capacity, so a High merchant is a priority for review, not a confirmed problem. Within a tier, review merchants in order of score, starting from the highest.

Escalation for High tier. High tier merchants should be reviewed within 7 days. The analyst checks the top driver first, then confirms the numbers against transaction records, then decides whether to escalate, keep monitoring or dismiss. The model recommends and the analyst decides.

Escalation for Medium tier. Medium tier merchants should be reviewed within 30 days or sooner if their score rises. Keep them on a watch list and recheck at the next scoring cycle.

Top driver: chargebacks versus peers. When the top driver is chargebacks versus peers, suggested checks include the share of chargebacks marked as fraud versus other dispute reasons, the largest disputed transactions, and whether a few cards account for most chargebacks.

Top driver: chargebacks versus own past. When the top driver is chargebacks versus the merchant's own past, suggested checks include the date the increase began, any change in the merchant's products, prices or sales channel, and whether the increase is steady or caused by a single day.

Top driver: declines. When the top driver is declines, suggested checks include the decline reasons, repeated attempts with small amounts, attempts concentrated on few cards or short time windows, and any technical or payment setup change at the merchant.

Top driver: volume spike. A sudden change in volume is a weak signal on its own because it can come from a genuine sales event. Suggested checks include whether the spike matches a known promotion or season, and whether average ticket size or card concentration also changed.

Top driver: none. The merchant has no significant risk signals and needs no investigation beyond routine monitoring.

Data limits and reporting. Chargebacks from the last 45 days of data are incomplete, so recent months can look cleaner than they are. Analyses use a snapshot date where chargebacks have fully arrived. Briefs must use only the numbers provided, must not calculate new figures, and must describe findings with careful wording such as "indicates elevated risk" or "is worse than peers".
