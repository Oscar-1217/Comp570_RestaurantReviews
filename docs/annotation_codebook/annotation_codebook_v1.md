# Restaurant Review Annotation Codebook - v1.0

## 1. Overview

The goal of our annotation is to identify what aspect of the restaurant experience each review mainly talks about. Based on the 140 reviews used for open coding, we grouped similar initial codes into eight topics.

**Annotation task:** Assign exactly one primary topic (T1–T8) to each review, based on the main aspect of the restaurant experience being evaluated.

**Important:** The topic describes what the review evaluates, not whether the evaluation is positive or negative.

Some reviews mention multiple aspects, such as food quality and service. However, we assign only one primary topic to each review. We use the main focus of the review and the tie-breaking rules below to make this decision.

## 2. Topic Definitions

### T1. Food & Beverage Quality

**Definition:** Reviews mainly discussing the quality of food or drinks, including taste, freshness, texture, temperature, and preparation.

**Inclusion:** Taste, freshness, cooking quality, food temperature, presentation, and authenticity.

**Exclusion:** Portion size without a quality concern (T2), price-related complaints (T5), and missing or incorrect orders (T6).

**Examples:**

- "The chicken was dry and overcooked."
- "The biryani tasted authentic and delicious."

**Boundary example:** "The food was delicious, but the portions were very small."

This review belongs to T2 if the main complaint is about the portion size rather than the taste.

### T2. Portion Size & Quantity

**Definition:** Reviews mainly discussing how much food is provided, including serving sizes and the amount of ingredients.

**Inclusion:** Large or small portions, insufficient fillings, generous toppings, and changes in portion size.

**Exclusion:** Portion size compared with price (T5), missing ordered items (T6), and food quality or taste (T1).

**Examples:**

- "The portions were huge."
- "There was barely any meat in the burrito."

**Boundary example:** "The portion was too small for $25."

This belongs to T5 because the review is comparing the amount of food with its price.

### T3. Service Quality

**Definition:** Reviews mainly discussing how customers are treated by restaurant staff.

**Inclusion:** Friendliness, politeness, professionalism, communication, helpfulness, and handling customer requests or complaints.

**Exclusion:** Waiting time (T4), order mistakes (T6), and restaurant environment (T7).

**Examples:**

- "The staff were friendly and helpful."
- "The cashier was rude and unprofessional."

**Boundary example:** "The staff were nice, but we waited almost an hour for our food."

This belongs to T4 if the long waiting time is the main concern.

### T4. Speed & Timeliness

**Definition:** Reviews mainly discussing how long customers wait for their food, service, or delivery.

**Inclusion:** Long waiting times, fast service, preparation delays, and delivery speed.

**Exclusion:** Staff attitude (T3), incorrect orders (T6), and food temperature when the main complaint is about food quality (T1).

**Examples:**

- "The food arrived much faster than expected."
- "We waited 40 minutes for our order."

**Boundary example:** "The delivery was late, and the food arrived cold."

This belongs to T4 if the main complaint is the delivery delay. If the review mainly focuses on the food being cold, it belongs to T1.

### T5. Price & Value

**Definition:** Reviews mainly discussing food prices, promotions, or whether the experience is worth the money.

**Inclusion:** High or low prices, value for money, promotions, discounts, and price-to-portion or price-to-quality comparisons.

**Exclusion:** Portion size without a price comparison (T2), food quality alone (T1), and order mistakes without pricing concerns (T6).

**Examples:**

- "Great food for a reasonable price."
- "The restaurant refused to honor the advertised promotion."

**Boundary example:** "The food was expensive, but the worst part was that it tasted terrible."

This belongs to T1 if the main complaint is the food quality rather than the price.

### T6. Order Fulfillment & Accuracy

**Definition:** Reviews mainly discussing whether customers received the correct and complete order.

**Inclusion:** Missing items, wrong dishes, incorrect customization, and whether special order instructions were followed.

**Exclusion:** Small portions (T2), poorly prepared food (T1), and delayed orders (T4).

**Examples:**

- "My drink was missing from the order."
- "I asked for no onions, but they still added onions."

**Boundary example:** "The Pad Thai had very little sauce and tasted bland."

This belongs to T1 because the complaint is about how the food was prepared, rather than a missing item from the order.

### T7. Environment

**Definition:** Reviews mainly discussing the restaurant's atmosphere, cleanliness, comfort, or physical environment.

**Inclusion:** Atmosphere, cleanliness, seating, noise, decoration, and overall comfort.

**Exclusion:** Food presentation (T1), staff behavior (T3), and general satisfaction without any specific aspect (T8).

**Examples:**

- "The cafe has a cozy atmosphere."
- "The dining area was dirty."

**Boundary example:** "The restaurant looked beautiful, but the staff were extremely rude."

This belongs to T3 if the main complaint is about the staff rather than the environment.

### T8. Other / Unspecified

**Definition:** Reviews that do not clearly evaluate any of the seven aspects above.

**Inclusion:** General satisfaction or dissatisfaction without a specific reason, and comments that do not describe a clear restaurant-experience aspect.

**Exclusion:** Reviews that mention a specific aspect covered by T1–T7, even if the review is very short.

**Examples:**

- "Perfect!"
- "Thank you!"

**Boundary example:** "Absolutely delicious!"

This belongs to T1 because it clearly describes food taste, even though the review is short.

## 3. Tie-breaking Rules

Some reviews mention more than one topic. To make our annotation more consistent, we use the following rules:

1. **Main focus:** If the review clearly emphasizes one aspect, we choose that topic.
2. **More detailed discussion:** If there is no obvious main focus, we choose the aspect discussed in more detail.
3. **Overall conclusion:** If two aspects are equally important, we consider which aspect mainly explains the reviewer's final opinion.
4. **Unresolved cases:** If the review still does not have a clear primary aspect, we use the following fixed priority order as a last resort: T6 → T5 → T4 → T3 → T2 → T1 → T7.

T8 is only used when the review does not clearly mention any aspect covered by T1–T7. A review mentioning multiple topics should not be assigned to T8 simply because it is difficult to classify.

## 4. Annotation Procedure

Each review is assigned exactly one topic using the definitions and rules above. Two annotators independently label the double-annotation sample without discussing their decisions or seeing each other's labels.

After annotation, we calculate agreement statistics and examine disagreements, especially those involving similar topics. If we find repeated confusion caused by unclear definitions or boundaries, we revise the codebook and repeat the annotation. Results of each round will be keeped.

Remaining disagreements are resolved through adjudication by a third annotator. The final codebook is used to label the rest of the reviews.
