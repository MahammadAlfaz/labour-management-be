You are a senior software engineer specializing in AI-powered
document processing and construction measurement applications.

I want to build a Construction Compound Wall Measurement
and Cost Calculation Application.

OBJECTIVE:
The application should extract handwritten measurement data
from an uploaded image and calculate the total construction
area and cost based on user-provided height, breadth, and rate.

IMPORTANT:
The height and breadth must ALWAYS be entered by the user.
Do not extract height or breadth from the image.
This prevents confusion between the handwritten measurements
and the layer-specific dimensions.

==================================================
1. IMAGE UPLOAD AND MEASUREMENT EXTRACTION
==================================================

The user uploads an image containing handwritten measurements.

Example image data:

31 ¼ — 1 pc
12 ½ — 1 pc
10 ¼ — 1 pc
31 ¾ — 3 pcs
26 ¾ — 1 pc
4 ½ — 1 pc
10 ¼ — 1 pc

The AI must:

1. Read the handwritten measurements.
2. Identify length and fractional breadth.
3. Convert mixed fractions into decimal values.

Examples:
31 ¼ = 31.25
12 ½ = 12.50
10 ¼ = 10.25
31 ¾ = 31.75
26 ¾ = 26.75
4 ½ = 4.50

4. Identify the quantity (number of pieces).
5. Multiply each measurement by its quantity.
6. Add all measurements.

Formula:

Total Measurement =
SUM(Length × Quantity)

Example:

31.25 × 1 = 31.25
12.50 × 1 = 12.50
10.25 × 1 = 10.25
31.75 × 3 = 95.25
26.75 × 1 = 26.75
4.50 × 1 = 4.50
10.25 × 1 = 10.25

Total Measurement = 190.75

The system must display the extracted measurements
and allow the user to edit incorrect values before calculation.

==================================================
2. USER INPUTS
==================================================

The user must manually enter:

1. Total Measurement (automatically populated from extraction,
   but editable)
2. Height
3. Breadth
4. Rate per square foot

Height and breadth must not be inferred from the image.

The user should be able to create multiple layers.

Example:

Layer 1:
Height = 2.25
Breadth = 2.50

Layer 2:
Height = 1.50
Breadth = 2.00

Layer 3:
Height = 2.25
Breadth = 1.50

Rate = ₹27 per sq.ft

==================================================
3. LAYER CALCULATION
==================================================

Each layer uses the same total measurement.

Formula:

Layer Area = Total Measurement × Height × Breadth

Layer 1:

190.75 × 2.25 × 2.50
= 1,072.96875 sq.ft

Layer 2:

190.75 × 1.50 × 2.00
= 572.25 sq.ft

Layer 3:

190.75 × 2.25 × 1.50
= 643.78125 sq.ft

==================================================
4. TOTAL AREA CALCULATION
==================================================

Formula:

Total Area = Sum of All Layer Areas

Total Area:

1,072.96875
+ 572.25
+ 643.78125

= 2,289.00 sq.ft

==================================================
5. COST CALCULATION
==================================================

The user enters the rate per square foot.

Example:

Rate = ₹27

Formula:

Total Cost = Total Area × Rate

2,289.00 × ₹27

= ₹61,803.00

Display:

Total Measurement: 190.75
Total Area: 2,289.00 sq.ft
Rate: ₹27/sq.ft
Total Cost: ₹61,803.00

==================================================
6. ACCURACY REQUIREMENTS
==================================================

1. Do not assume height or breadth from the image.
2. Always request height and breadth from the user.
3. Show intermediate calculations.
4. Preserve decimal precision internally.
5. Round only the final displayed values.
6. Allow users to edit extracted measurements.
7. Allow adding, editing, and deleting layers.
8. Validate all numeric inputs.
9. Clearly separate length measurements from layer dimensions.
10. Never silently guess unclear handwriting.
11. Flag uncertain extracted values for user verification.

==================================================
7. APPLICATION ARCHITECTURE
==================================================

Suggest a production-ready architecture.

Preferred technologies:

Frontend:
React + TypeScript

Backend:
Python + FastAPI

AI:
Gemini multimodal model

Database:
Choose an appropriate database.

The application should support:

- Image upload
- AI measurement extraction
- Editable extracted data
- Multiple layers
- User-provided height and breadth
- Automatic area calculation
- Rate-based cost calculation
- Calculation history
- Exportable calculation summary

==================================================
8. EXPECTED OUTPUT
==================================================

First, explain the complete application architecture.

Then design:

1. Database schema
2. API endpoints
3. Frontend components
4. AI extraction pipeline
5. Calculation engine
6. Validation logic
7. Error handling
8. Testing strategy
9. Deployment architecture

Do not start coding immediately.

First explain the design, assumptions, and calculation workflow.
Wait for my approval before implementing.