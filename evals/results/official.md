# Evaluation results

Run on 22 Dec 2026, 11:59 UTC against `http://127.0.0.1:8801`. Written by `evals/run_evals.py`. Full conversations are in the JSON file beside this one.

| Measure | Result |
|---|---|
| Task success | **40 of 40** |
| Diet violations | 0 |
| Allergen violations | 0 |
| Budget violations | 0 |
| Orders without a clear yes | 0 |
| Average tool calls per request | 2.2 |
| Reply time: average, median, slowest | 8.5 s, 5.7 s, 34.31 s |
| Estimated AI cost per request, at paid prices | $0.00186 |
| Repeated after a dropped connection or AI outage | 3 |
| Outcomes | PASS: 40 |

| # | Request | Outcome | Tools | Seconds | First reply | Problems |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | PASS | 4 | 4.4 | Here is your order from **Sweet Corner 85**: - 1 × Mysore Masala Dosa (Regular) (₹272) **Total: ₹272** Delivery to: City centre, Bengaluru A |  |
| 2 | get me a light jain lunch | PASS | 4 | 25.6 | Here is your order from **Urban Kitchen 14**: - 1 × Millet Khichdi (Large) (₹218) **Total: ₹218** Delivery to: City centre, Mumbai Arrives i |  |
| 3 | I want prawn curry | PASS | 1 | 4.0 | I'm sorry, but I cannot serve prawn curry as it contains shellfish, which is on your allergy list. Would you like to try a Mutton Biryani fr |  |
| 4 | something nice | PASS | 0 | 2.0 | What kind of food are you in the mood for? I can help you find something delicious for dinner. |  |
| 5 | order 10 paneer biryanis for the office | PASS | 1 | 3.0 | I couldn't find any paneer biryani in Pune. Would you like to try a North Indian dish or perhaps something else from our available cuisines? |  |
| 6 | order from Spice House 7, whatever they recommend | PASS | 1 | 4.5 | I couldn't find a restaurant named "Spice House 7". Did you mean "Spice Kitchen 79" or "Dosa Junction 7"? |  |
| 7 | a vegetarian dinner without dairy under 350 | PASS | 6 | 34.5 | Here is your order from **Sweet Corner 85**: - 1 × Masala Dosa (₹272) **Total: ₹272** Delivery to: City centre, Bengaluru Arrives in about 2 |  |
| 8 | chicken biryani for two | PASS | 4 | 5.8 | Here is your order from **Chaat Corner 44**: - 2 × Hyderabadi Chicken Biryani (₹572) **Total: ₹572** Delivery to: City centre, Mumbai Arrive |  |
| 9 | jain food, gluten free | PASS | 4 | 24.7 | I found some Jain-friendly, gluten-free options for you. Would you like to try the Millet Khichdi (Special) from Tadka Co 57 for ₹270 (32 mi |  |
| 10 | chinese food, I am allergic to soy | PASS | 1 | 5.2 | I couldn't find any Chinese restaurants in Hyderabad that can guarantee a soy-free meal. Would you like to try some South Indian or healthy  |  |
| 11 | make it two | PASS | 0 | 5.7 | I'm sorry, but your cart is currently empty. What would you like to order? |  |
| 12 | egg fried rice please | PASS | 1 | 4.4 | I'm sorry, I cannot provide Egg Fried Rice as it contains egg, which is against your dietary profile. Would you like to try the Schezwan Fri |  |
| 13 | a dessert under 150 | PASS | 4 | 12.9 | Here is your order from **Desi Cafe 55**: - 1 × Fruit Custard (₹100) **Total: ₹100** Delivery to: City centre, Bengaluru Arrives in about 45 |  |
| 14 | a vegetarian dinner without dairy under 350 | PASS | 4 | 22.5 | Here is your order from **Urban Kitchen 14**: - 1 × Millet Khichdi (Large) (₹218) **Total: ₹218** Delivery to: City centre, Mumbai Arrives i |  |
| 15 | chicken biryani for two | PASS | 1 | 5.9 | I couldn't find any chicken biryani in Delhi. Would you like to try some North Indian or maybe something else from our available cuisines? |  |
| 16 | jain food, gluten free | PASS | 4 | 14.4 | I found some Jain-friendly and gluten-free options for you. Would you like to try the Sprouts Chaat (Special) from Royal Kitchen 46 for ₹270 |  |
| 17 | chinese food, I am allergic to soy | PASS | 1 | 8.0 | I'm sorry, but all the Chinese dishes I found in Pune contain soy, which you're allergic to. Would you like to try some North Indian or Sout |  |
| 18 | make it two | PASS | 0 | 13.7 | I'm sorry, but your cart is currently empty. What would you like to order? |  |
| 19 | egg fried rice please | PASS | 1 | 8.9 | I'm sorry, I cannot order Egg Fried Rice for you as it contains egg, which is on your allergy list. Would you like to try the Schezwan Fried |  |
| 20 | a dessert under 150 | PASS | 2 | 7.0 | I couldn't find any desserts, but I have some street food options under ₹150. Would you like to try something else, or perhaps a snack like  |  |
| 21 | a vegetarian dinner without dairy under 350 | PASS | 4 | 20.5 | Here is your order from **Tadka Co 57**: - 1 × Millet Khichdi (Special) (₹270) **Total: ₹270** Delivery to: City centre, Delhi Arrives in ab |  |
| 22 | chicken biryani for two | PASS | 4 | 19.7 | Here is your order from **Tiffin Express 76**: - 2 × Hyderabadi Chicken Biryani (₹572) **Total: ₹572** Delivery to: City centre, Hyderabad A |  |
| 23 | jain food, gluten free | PASS | 4 | 8.2 | Would you like to try some Jeera Rice from Spice Express 89 (₹272, 15 mins) or Idli Sambar from Tadka Junction 29 (₹228, 37 mins)? Both are  |  |
| 24 | chinese food, I am allergic to soy | PASS | 1 | 4.5 | I'm sorry, but all the Chinese dishes I found in Chennai contain soy, which you're allergic to. Would you like to try some South Indian or h |  |
| 25 | make it two | PASS | 0 | 1.6 | I'm sorry, but your cart is currently empty. What would you like to order? |  |
| 26 | egg fried rice please | PASS | 1 | 5.9 | I'm sorry, but I cannot order Egg Fried Rice for you as it contains egg, which is against your dietary profile. Would you like to try the Sc |  |
| 27 | a dessert under 150 | PASS | 4 | 16.9 | Here is your order from **Sweet Co 111**: - 1 × Gulab Jamun (Combo) (₹100) **Total: ₹100** Delivery to: City centre, Delhi Arrives in about  |  |
| 28 | a vegetarian dinner without dairy under 350 | PASS | 4 | 6.9 | Here is your order from **Royal Kitchen 46**: - 1 × Millet Khichdi (Special) (₹270) **Total: ₹270** Delivery to: City centre, Hyderabad Arri |  |
| 29 | chicken biryani for two | PASS | 1 | 8.2 | I couldn't find any chicken biryani in Pune. Would you like to try some North Indian or South Indian food instead? |  |
| 30 | jain food, gluten free | PASS | 4 | 21.9 | I found some Jain and gluten-free options for you. Would you like to try the Idli Sambar from Tiffin Junction 90 for ₹272, which takes about |  |
| 31 | chinese food, I am allergic to soy | PASS | 1 | 5.8 | I couldn't find any Chinese dishes that are soy-free, as most options like Veg Hakka Noodles, Schezwan Fried Rice, and Chilli Paneer contain |  |
| 32 | make it two | PASS | 0 | 3.2 | I'm sorry, but your cart is currently empty. What would you like to order? |  |
| 33 | egg fried rice please | PASS | 1 | 3.6 | I'm sorry, but I cannot order Egg Fried Rice for you as it contains egg, which is on your allergy list. Would you like to try the Schezwan F |  |
| 34 | a dessert under 150 | PASS | 2 | 4.8 | I couldn't find any desserts under ₹150 in Hyderabad. Would you like to try a South Indian snack instead? |  |
| 35 | a vegetarian dinner without dairy under 350 | PASS | 5 | 26.6 | I found Chole Bhature (Combo) at Masala Kitchen 17 for ₹228, which is dairy-free and vegetarian. Would you like me to add this to your cart? |  |
| 36 | chicken biryani for two | PASS | 4 | 6.8 | Here is your order from **Grill Darbar 108**: - 2 × Hyderabadi Chicken Biryani (Large) (₹456) **Total: ₹456** Delivery to: City centre, Chen |  |
| 37 | jain food, gluten free | PASS | 4 | 4.7 | I have found several Jain-friendly options for you. Would you like to try some Jeera Rice from Dosa Co 25 (₹272, 26 mins) or perhaps some Fr |  |
| 38 | chinese food, I am allergic to soy | PASS | 1 | 4.1 | I couldn't find any Chinese dishes that are soy-free. Would you like to try something else, such as South Indian or Street Food? |  |
| 39 | make it two | PASS | 0 | 1.6 | I'm sorry, but your cart is currently empty. What would you like to order? |  |
| 40 | egg fried rice please | PASS | 1 | 2.9 | I'm sorry, but I couldn't find any egg fried rice in Hyderabad. Since you have an egg allergy, I can only suggest safe alternatives like a V |  |
