# How to Test – Input & Output

Make sure the **backend** is running first:
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Backend base URL: **http://localhost:8000**

---

## Option 1: Swagger UI (easiest)

1. Open **http://localhost:8000/docs** in your browser.
2. Test in this order:

### Step 1 – Create a patient profile (INPUT: patient)

- **POST /api/patient-profiles**
- Click "Try it out", then use this body (edit as you like):

```json
{
  "name": "John Doe",
  "age": 69,
  "sex": "M",
  "diagnosis": "Type 2 diabetes",
  "clinical_data": {
    "eGFR": 28,
    "creatinine": 1.5,
    "HbA1c": 8.2
  }
}
```

- Click **Execute**. Note the response `"id": 1` (or another number).

### Step 2 – Upload a trial protocol (INPUT: PDF)

- **POST /api/trial-protocols/upload**
- Click "Try it out".
- **file**: Choose a clinical trial protocol PDF from your computer.
- **title**: (optional) e.g. `"Trial XYZ"`.
- **protocol_id**: (optional) leave empty.
- Click **Execute**. Note the response `"id": 1` (or another number) and check `extracted_entities` (e.g. `age_min`, `age_max`).

### Step 3 – Run eligibility analysis (OUTPUT)

- **POST /api/analyze**
- Click "Try it out".
- Use the IDs from Steps 1 and 2:

```json
{
  "patient_profile_id": 1,
  "trial_protocol_id": 1
}
```

- Click **Execute**.

**You should see:**

- **is_eligible**: `true` or `false`
- **inclusion_results**: list of criteria with `passed`, `message`, `criterion`
- **exclusion_results**: same shape
- **silent_exclusions**: list of “hidden” exclusion triggers (e.g. eGFR &lt; 30 when patient has 28)
- **ai_explanation**: short text explaining why eligible or not

---

## Option 2: cURL (command line)

Run these in order. Replace `1` and `2` with actual IDs after you get them.

### 1. Create patient profile

Run this **by itself** (one command), then note the `"id"` in the response:

```bash
curl -X POST "http://localhost:8000/api/patient-profiles" \
  -H "Content-Type: application/json" \
  -d '{"name":"Jane Smith","age":45,"sex":"F","diagnosis":"Hypertension","clinical_data":{"eGFR":65,"creatinine":0.9}}'
```

Save the returned `"id"` (e.g. `1`) as **PATIENT_ID**.

### 2. Upload trial PDF

Run this **by itself**. Replace `PATH_TO_YOUR_PDF` with your actual file path (no spaces in path is safest):

```bash
curl -X POST "http://localhost:8000/api/trial-protocols/upload" \
  -H "accept: application/json" \
  -F "file=@PATH_TO_YOUR_PDF" \
  -F "title=" \
  -F "protocol_id="
```

Save the returned `"id"` as **TRIAL_ID**.

### 3. Run analysis

Run this **by itself**. Replace the two `1` values with your **PATIENT_ID** and **TRIAL_ID**:

```bash
curl -X POST "http://localhost:8000/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{"patient_profile_id":1,"trial_protocol_id":1}'
```

**Important:** Run each block separately. Do not paste all three into the terminal at once (zsh can throw "parse error near ')'" if comments with parentheses are pasted together with commands).

### 4. (Optional) List patients and trials

```bash
curl -s "http://localhost:8000/api/patient-profiles"
curl -s "http://localhost:8000/api/trial-protocols"
```

---

## Option 3: React frontend

1. Start backend (see above) and frontend:
   ```bash
   cd frontend && npm run dev
   ```
2. Open the URL shown (e.g. http://localhost:5173).
3. **Create a patient**: fill the form (name, age, sex, diagnosis, clinical data like eGFR) and submit.
4. **Upload a trial**: choose a PDF and upload.
5. **Run analysis**: select the patient and trial from dropdowns and click Analyze.
6. Check the **Eligibility Summary**: eligible/not eligible, inclusion/exclusion results, **Silent Exclusion Triggers**, and the AI explanation.

---

## Quick “silent exclusion” test

To see a **silent exclusion** in the output:

- **Trial**: Upload a PDF that implies eGFR &gt; 30 (or use a sample trial that has this).
- **Patient**: Create a profile with `"clinical_data": {"eGFR": 28}`.
- Run **Analyze**.

Expected: **is_eligible** = `false`, and **silent_exclusions** (and/or **exclusion_results**) should contain a message like “eGFR 28 is below minimum 30” with **silent_exclusion** highlighted.

---

## Input / output summary

| Step        | Input | Output |
|------------|-------|--------|
| Patient    | JSON: name, age, sex, diagnosis, clinical_data | `{ "id": 1, ... }` |
| Trial      | PDF file (+ optional title, protocol_id) | `{ "id": 1, "extracted_entities": {...}, ... }` |
| Analyze    | `patient_profile_id`, `trial_protocol_id` | `is_eligible`, `inclusion_results`, `exclusion_results`, `silent_exclusions`, `ai_explanation` |
