duplicate values = 0
null_values = 0
total_merchants = 693  
total categories = 14
total fraud = 9651
mean fraud/fraud rate = 0.005210014716091717

Average transactions per merchant: 1,852,394 / 693 ≈ 2,670 over 24 months, or about 111 a month
Average fraud cases per merchant: 9,651 / 693 ≈ 14 over 24 months, or about 0.6 a month

Category group	                    Shareofalltrxns	 Shareofallfraud
shopping_net, misc_net, grocery_pos	   about 22%	   about 58%
The other 11 categories	               about 78%	   about 42%

"3 categories are 22% of volume but 58% of fraud."

since fraud rate varies by category, it is important to consider the distribution of transactions and fraud cases across different categories when analyzing the overall fraud rate. The high concentration of fraud in certain categories suggests that targeted fraud prevention measures may be more effective than a one-size-fits-all approach.

and internet fraud is a significant concern, particularly in the '_net' categories.

1. Add a minimum-evidence rule: flag a merchant only if it has at least 5 chargebacks in the window.
2. Use 90-day windows for trends and 180-day windows for stable rate comparisons.
3. real data - transactions and fraud flags 
   synthetic data - chargebacks, refunds, declines and merchant attributes


transaction_clean.csv is the cleaned dataset with the following columns:
- merchant_id: unique identifier for each merchant
- category: the category of the merchant (e.g., shopping_net, grocery_pos, etc.)
- transaction_id: unique identifier for each transaction
- mdr_percent: this is the fee merchant pays per sale (1.4-3.2%)
- transaction_amount: the amount of the transaction
- onboarding_date: the date the merchant was onboarded(30 to 400 days before first transaction date)
- ff_rate: friendly fraud rate(real customer dispute on legitimate purchase)
- refund_rate: (customer-initiated refund)(about 6% for online and 3% for in-store)
- decline_rate: between 1-15%
- refund_rate: is dated 1-30 daysafter the sale
- declines : these are delibrately added as we only had successful transactions
- All peer comparisons use a snapshot date of 16 Nov 2020, the latest date for which chargebacks are fully observed (the 45-day maximum dispute window before the end of data).
- So 16 Nov is the latest date where the numbers are still fair. That is the principle: pick the most recent date whose data is complete.
- The z-score is (my rate − peer average) ÷ peer spread(std daviation)
- PERCENT_RANK() gives each merchant its rank inside its category, from 0 (best) to 1 (worst)
- scoring:
score is naturally 0-100. Chargebacks total 55, declines 35 and volume 10, a ranking by how directly each signal points to a problem.
Signal	              Points	      Why
Chargebacks vs peers	    30	      Chargebacks are the clearest risk for an acquirer (money lost, card network   penalties)
Chargebacks vs own past	 25	      Getting worse matters as much as being high
Declines vs own past	    20	      Sudden declines can mean card testing
Declines vs peers	       15	      Some merchants are naturally decline-heavy, so a high level alone is less alarming
Volume spike	          10	      A spike is a weak clue alone: it could be a great sales day

- scaling examples for better understanding:
Merchant X:
chargeback z-score = 3 → scale gives 0.67
has 8 chargebacks, so cb_ok is True

Points = 30 × 0.67 = 20 points

Merchant Y:
chargeback z-score = 3 → scale gives 0.67
has only 2 chargebacks, so cb_ok is False

- out of all 25 planted issues we are able to identify 18 merchants from our top 35 merchants from EDA
tier               Low  Medium  High
planted_risk_type                   
chargeback_surge     1       3    11
decline_surge        0       3     7
normal             589      62    17

in this 17 normal are high these are false alarms(that are not planted but arised from actual data based on score)


Step	       Where in your code	   What happens
Retrieve	     get_policy(...)	      Finds the 2 policy paragraphs closest in meaning to the query
Augment	     make_prompt(facts, policy)	Puts the merchant's facts and the retrieved paragraphs into one prompt
Generate	     client.models.generate_content(...) in make_brief	Gemini writes the brief from that prompt

- after reating AI.py or rag based responses we tested it on 30 samples 10 for each tier(high, med, low) and after respnses we did the following: 1. changed the prompt, facts and tests after seeing failures on these same 30 merchants, so 100% is not an independent estimate.