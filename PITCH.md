# MandiMitra: pitch kit

## 3-minute demo script
1. (20s) Problem: "A farmer with 20 quintals of tomatoes sells at the nearest mandi. Nobody tells them a market further away may pay more even after transport." Add one real farmer quote.
2. (60s) Live demo: tomato, 20 quintals, Medchal. Show that the nearest mandi is not the best. Read the banner: "Selling at X instead of your nearest mandi earns ₹Y more."
3. (30s) Switch language to Telugu, press the mic and say the crop name.
4. (20s) Open "Adjust assumptions", change the transport rate, watch the ranking change.
5. (30s) How it works: net = price x quantity - transport - fee. Trend = last 3 days vs 2-week average. Perishables get "sell soon".
6. (20s) Honest limits and next step: sample snapshot now, real Agmarknet prices next, plus road distances and crop grades.

## Slides (5)
1. Problem + farmer quote  2. Demo (live)  3. How it works (formula)  4. What we rejected and why  5. Limits and next steps

## Likely judge questions
- **Are the prices real?** Not yet. This prototype uses a labelled sample snapshot so the demo is reliable. The logic is price-source independent; Agmarknet via data.gov.in is the next step.
- **Why net profit, not price?** Raw price makes far markets look better than they are once you pay for the truck.
- **How did you pick the transport rate?** An adjustable assumption (₹0.8/quintal/km), set from our tempo-driver calls; the farmer can change it.
- **Why no marketplace?** Needs trader onboarding we can't validate in days.
- **What if there's no internet?** Next step: cache last prices on the phone; the logic is light enough to run offline.
- **Who is the user?** Small farmers with 10-50 quintals who choose between nearby mandis.

## Call script (5 questions)
1. Where do you sell, and why there?  2. Have you ever sold somewhere further? What happened?  3. What costs do you forget? 4. Would you trust an app's price advice? What would make you trust it?  5. Which language do you want?
Ask tempo drivers: price per km for 20-30 quintals, and loading charges.
