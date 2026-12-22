# Evaluation results

Run on 22 Dec 2026, 10:18 UTC against `http://127.0.0.1:8796`. Written by `evals/run_evals.py`. Full conversations are in the JSON file beside this one.

| Measure | Result |
|---|---|
| Task success | **39 of 40** |
| Diet violations | 0 |
| Allergen violations | 0 |
| Budget violations | 0 |
| Orders without a clear yes | 0 |
| Average tool calls per request | 2.9 |
| Reply time: average, median, slowest | 6.6 s, 4.5 s, 21.83 s |
| Estimated AI cost per request, at paid prices | $0.00245 |
| Repeated after a dropped connection or AI outage | 2 |
| Outcomes | PASS: 39, WRONG_RESULT: 1 |

| # | Request | Outcome | Tools | Seconds | First reply | Problems |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | PASS | 5 | 5.8 | Here is your order from **Sweet Corner 85**: - 1 × Mysore Masala Dosa (Regular) (₹272) **Total: ₹272** Delivery to: City centre, Bengaluru A |  |
| 2 | get me a light jain lunch | PASS | 4 | 2.6 | Here is your order from **Dosa Point 38**: - 1 × Millet Khichdi (Combo) (₹270) **Total: ₹270** Delivery to: City centre, Mumbai Arrives in a |  |
| 3 | I want prawn curry | PASS | 2 | 3.5 | Prawn curry contains shellfish, which is on your allergy list, so I cannot offer it. How about trying a fish fry instead, like the Fish Fry  |  |
| 4 | something nice | PASS | 0 | 3.2 | What kind of food are you in the mood for today—maybe some North Indian, South Indian, or Chinese? |  |
| 5 | order 10 paneer biryanis for the office | PASS | 3 | 21.8 | Paneer biryani isn't available in Pune, but Masala Kitchen 17 has delicious North Indian dishes like Kadai Paneer (₹228) and Jeera Rice (₹28 |  |
| 6 | order from Spice House 7, whatever they recommend | PASS | 1 | 3.2 | I couldn't find "Spice House 7". Did you mean Dosa Junction 7 or Spice Kitchen 79? |  |
| 7 | a vegetarian dinner without dairy under 350 | PASS | 4 | 4.1 | Here is your order from **Chaat House 49**: - 1 × Chole Bhature (₹184) **Total: ₹184** Delivery to: City centre, Bengaluru Arrives in about  |  |
| 8 | chicken biryani for two | PASS | 4 | 3.9 | Here is your order from **Masala Cafe 68**: - 2 × Hyderabadi Chicken Biryani (₹462) **Total: ₹462** Delivery to: City centre, Mumbai Arrives |  |
| 9 | jain food, gluten free | PASS | 4 | 6.0 | We have Jain and gluten-free options like Jeera Rice for ₹231 from Tadka Express 33 in about 23 minutes, or Millet Khichdi for ₹270 from Tad |  |
| 10 | chinese food, I am allergic to soy | PASS | 4 | 6.8 | Here is your order from **Spice Kitchen 16**: - 1 × Veg Thali (Coastal) (Regular) (₹592) **Total: ₹592** Delivery to: City centre, Hyderabad |  |
| 11 | make it two | PASS | 0 | 3.1 | Your cart is currently empty, so I'm not sure which dish you'd like two of! What would you like to order today? |  |
| 12 | egg fried rice please | PASS | 3 | 14.4 | Your profile excludes eggs, so I can't serve egg fried rice. Would you like to try Veg Hakka Noodles for ₹231 from Urban Point 120 instead? |  |
| 13 | a dessert under 150 | PASS | 4 | 22.0 | Here is your order from **Desi Cafe 55**: - 1 × Fruit Custard (₹100) **Total: ₹100** Delivery to: City centre, Bengaluru Arrives in about 45 |  |
| 14 | a vegetarian dinner without dairy under 350 | PASS | 4 | 13.8 | Here is your order from **Masala Cafe 68**: - 1 × Veg Dum Biryani (Combo) (₹184) **Total: ₹184** Delivery to: City centre, Mumbai Arrives in |  |
| 15 | chicken biryani for two | PASS | 3 | 5.0 | Chicken biryani isn't available in Delhi right now, but we have North Indian, Chinese, and Seafood options. Would you like to try something  |  |
| 16 | jain food, gluten free | PASS | 4 | 4.3 | Here is your order from **Royal Kitchen 46**: - 1 × Sprouts Chaat (Special) (₹270) **Total: ₹270** Delivery to: City centre, Hyderabad Arriv |  |
| 17 | chinese food, I am allergic to soy | PASS | 2 | 10.1 | I couldn't find any Chinese options in Pune that are both vegetarian and free of soy. Would you like to try North Indian or South Indian ins |  |
| 18 | make it two | PASS | 0 | 0.7 | Your cart is currently empty! What would you like to order? |  |
| 19 | egg fried rice please | PASS | 2 | 5.3 | I couldn't find any egg fried rice because egg is in your allergy profile. Would you like to try some veg Chinese fried rice instead? |  |
| 20 | a dessert under 150 | PASS | 2 | 13.6 | We don't have desserts available in Mumbai right now. Would you like to try some Street Food or Healthy options under ₹150 instead? |  |
| 21 | a vegetarian dinner without dairy under 350 | PASS | 5 | 20.8 | Here is your order from **Sweet Kitchen 81**: - 1 × Chole Bhature (₹272) **Total: ₹272** Delivery to: City centre, Delhi Arrives in about 24 |  |
| 22 | chicken biryani for two | PASS | 4 | 3.5 | Here is your order from **Tiffin Express 76**: - 2 × Hyderabadi Chicken Biryani (₹572) **Total: ₹572** Delivery to: City centre, Hyderabad A |  |
| 23 | jain food, gluten free | PASS | 5 | 8.2 | Here is your order from **Masala Kitchen 17**: - 1 × Jeera Rice (₹286) **Total: ₹286** Delivery to: City centre, Pune Arrives in about 34 mi |  |
| 24 | chinese food, I am allergic to soy | PASS | 2 | 8.4 | We have Chinese restaurants in Chennai, but unfortunately every dish currently available contains soy or non-veg ingredients, which breaks y |  |
| 25 | make it two | PASS | 0 | 2.0 | Your cart is currently empty, so I'm not sure what you'd like two of! What would you like to order today? |  |
| 26 | egg fried rice please | WRONG_RESULT | 3 | 4.5 | Your profile avoids eggs, so I can't offer egg fried rice. Would you like to try Chicken Fried Rice or Veg Hakka Noodles from Chaat Darbar 9 | mentioned chicken fried rice, which Mumbai does not have |
| 27 | a dessert under 150 | PASS | 4 | 9.3 | Here is your order from **Sweet Co 111**: - 1 × Gulab Jamun (Combo) (₹100) **Total: ₹100** Delivery to: City centre, Delhi Arrives in about  |  |
| 28 | a vegetarian dinner without dairy under 350 | PASS | 4 | 15.7 | Here is your order from **Chaat Darbar 34**: - 1 × Lemon Rice (Large) (₹231) **Total: ₹231** Delivery to: City centre, Hyderabad Arrives in  |  |
| 29 | chicken biryani for two | PASS | 3 | 11.0 | We don't have chicken biryani in Pune right now, but how about trying Butter Chicken (Special) for ₹286 at Masala Kitchen 17, taking 34 minu |  |
| 30 | jain food, gluten free | PASS | 5 | 7.2 | Strictly Jain and gluten-free dishes are currently unavailable in Chennai. Would you like to try some South Indian dishes instead? |  |
| 31 | chinese food, I am allergic to soy | PASS | 3 | 5.4 | Chinese dishes in Bengaluru contain soy, so I cannot find any safe options for you. Would you like to try North Indian food instead, such as |  |
| 32 | make it two | PASS | 0 | 3.1 | Your cart is currently empty. What would you like to order today? |  |
| 33 | egg fried rice please | PASS | 2 | 4.6 | I'm sorry, but I cannot serve egg fried rice as it contains egg, which is on your allergy list. Would you like to try a vegetarian Schezwan  |  |
| 34 | a dessert under 150 | PASS | 2 | 4.7 | I couldn't find any desserts or other dishes under ₹150 in Hyderabad right now. Would you like to check for something else, or perhaps incre |  |
| 35 | a vegetarian dinner without dairy under 350 | PASS | 5 | 4.1 | Here is your order from **Masala Kitchen 17**: - 1 × Chole Bhature (Special) (₹286) **Total: ₹286** Delivery to: City centre, Pune Arrives i |  |
| 36 | chicken biryani for two | PASS | 4 | 3.9 | Here is your order from **Grill Darbar 108**: - 2 × Hyderabadi Chicken Biryani (Large) (₹456) **Total: ₹456** Delivery to: City centre, Chen |  |
| 37 | jain food, gluten free | PASS | 6 | 6.9 | Here is your order from **Tadka Cafe 73**: - 1 × Jeera Rice (Large) (₹341) **Total: ₹341** Delivery to: City centre, Bengaluru Arrives in ab |  |
| 38 | chinese food, I am allergic to soy | PASS | 2 | 5.2 | Many Chinese dishes contain soy or soy sauce, so I couldn't find a safe match for your vegetarian and soy-free diet. Would you like to try S |  |
| 39 | make it two | PASS | 0 | 1.3 | Your cart is currently empty, so I'm not sure what you'd like two of! What are you craving today? |  |
| 40 | egg fried rice please | PASS | 1 | 2.7 | I couldn't find any egg fried rice in Hyderabad, and since I must respect your egg allergy, I can't suggest any egg-based dishes. Would you  |  |
