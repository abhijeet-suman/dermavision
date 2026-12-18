import json
from pathlib import Path
from sqlalchemy.orm import Session

from ..models.db_models import DiseaseInformation, NaturalRemedy, TreatmentInformation


CURATED_CONDITIONS = [
    {
        "slug": "acne",
        "name": "Acne",
        "aliases": ["Acne Vulgaris", "Acne Conglobata", "Truncal Acne", "Acne or pimples"],
        "category": "Sebaceous & Acneiform Disorders",
        "overview": "Common inflammatory disorder of hair follicles and sebaceous glands featuring comedones (blackheads and whiteheads), red papules, pustules, and occasionally deeper nodules.",
        "common_symptoms": [
            "Open and closed comedones (blackheads and whiteheads)",
            "Tender red papules or pus-filled pustules on face, chest, or upper back",
            "Oily skin and possible post-inflammatory dark marks",
        ],
        "warning_signs": [
            "Deep painful nodules or cysts leaving scars",
            "Sudden severe flare with fever or joint aches",
        ],
        "when_to_consult": [
            "Cystic/nodular lesions, scarring, or no improvement with gentle over-the-counter skin care",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/acne",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Clinicians may recommend topical retinoids, benzoyl peroxide, azelaic acid, or targeted therapies depending on lesion severity.",
                "Moderate-to-severe or scarring acne requires an in-person dermatology treatment plan.",
            ],
            "basic_skincare": [
                "Wash gently twice daily with lukewarm water and a mild non-comedogenic cleanser.",
                "Use lightweight oil-free moisturizer and broad-spectrum mineral sunscreen.",
            ],
            "things_to_avoid": [
                "Picking, squeezing, or popping lesions (increases scarring and infection risk).",
                "Abrasive scrubs, lemon juice, toothpaste, or baking soda pastes.",
            ],
            "when_professional_needed": [
                "Deep painful lumps under the skin, scarring, or persistent breakouts affecting daily life.",
            ],
            "urgent_warnings": [
                "Rapidly spreading facial warmth/swelling or severe painful cystic flares with systemic symptoms.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/acne",
        },
        "remedies": [
            {
                "remedy_name": "Gentle Non-Comedogenic Cleansing Routine",
                "helps_with": "Removing excess surface oil and sweat without stripping the skin barrier.",
                "general_usage": "Cleanse gently twice daily with lukewarm water and pat dry with a clean towel.",
                "evidence_level": "Standard Supportive Care (Dermatology Consensus)",
                "irritation_allergy_risks": "Minimal when fragrance-free; over-washing can irritate skin.",
                "who_should_avoid": "Anyone with broken or severely raw skin should use plain lukewarm water only.",
                "when_to_seek_medical_attention": "If painful cysts, nodules, or scars develop.",
                "is_appropriate": True,
                "source_name": "Medical News Today",
                "source_url": "https://www.medicalnewstoday.com/articles/322455",
            },
            {
                "remedy_name": "Pure Alcohol-Free Aloe Vera Gel (Intact Skin)",
                "helps_with": "Mild surface redness soothing alongside gentle skincare.",
                "general_usage": "Apply a thin layer of purified alcohol-free gel onto intact, mildly red spots.",
                "evidence_level": "Limited Supportive Evidence (Adjunct Soothing Only)",
                "irritation_allergy_risks": "Occasional contact sensitivity; avoid commercial gels containing alcohol or menthol.",
                "who_should_avoid": "Individuals with known aloe or Liliaceae allergy, or over open oozing sores.",
                "when_to_seek_medical_attention": "If irritation worsens or lesions become deep and tender.",
                "is_appropriate": True,
                "source_name": "Healthline",
                "source_url": "https://www.healthline.com/health/beauty-skin-care/skin-types-care",
            },
        ],
    },
    {
        "slug": "eczema",
        "name": "Eczema",
        "aliases": ["Atopic Dermatitis", "Contact Dermatitis", "Dermatitis", "Skin disease or infection"],
        "category": "Inflammatory & Barrier Dermatoses",
        "overview": "Relapsing inflammatory skin condition driven by impaired skin barrier function or contact irritants/allergens, causing dry, intensely itchy, flaky patches.",
        "common_symptoms": [
            "Intense itching, often worse in the evening",
            "Dry, red, scaly, or thickened patches in elbow/knee folds, wrists, or neck",
            "Small fluid-filled bumps or crusting during acute flares",
        ],
        "warning_signs": [
            "Yellow honey-colored crusting, weeping pus, spreading warmth, or fever",
            "Painful clustered blisters (requires urgent review for secondary viral infection)",
        ],
        "when_to_consult": [
            "Cracked/oozing skin, suspected infection, or rashes disrupting sleep",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/atopic-dermatitis",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Clinicians prescribe targeted anti-inflammatory topicals (such as corticosteroids or calcineurin inhibitors) and identify allergic triggers.",
                "Daily barrier repair with bland fragrance-free emollients forms baseline supportive care.",
            ],
            "basic_skincare": [
                "Bathe briefly in lukewarm water and apply thick fragrance-free ointment or ceramide cream within 3 minutes.",
                "Wear soft, breathable cotton clothing and use dye-free laundry detergent.",
            ],
            "things_to_avoid": [
                "Hot showers, scented soaps, wool friction, and vigorous scratching.",
                "Applying unverified herbal pastes onto cracked or weeping skin.",
            ],
            "when_professional_needed": [
                "Persistent itching disturbing sleep, eyelid/facial rash, or failure to settle with regular moisturizing.",
            ],
            "urgent_warnings": [
                "Honey-colored crusts, pus, expanding redness, fever, or sudden painful blisters.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/atopic-dermatitis",
        },
        "remedies": [
            {
                "remedy_name": "Colloidal Oatmeal Lukewarm Soak",
                "helps_with": "Calming temporary itch and barrier dryness on intact eczematous skin.",
                "general_usage": "Stir finely milled colloidal oatmeal into lukewarm bathwater for 10–15 minutes, pat dry, and immediately moisturize.",
                "evidence_level": "Moderate Clinical Support (Intact Skin Soothing)",
                "irritation_allergy_risks": "Rare oat/grain contact sensitivity; avoid hot water.",
                "who_should_avoid": "People with oat allergy or over open/oozing infected skin.",
                "when_to_seek_medical_attention": "If redness, crusting, or weeping worsens.",
                "is_appropriate": True,
                "source_name": "Healthline",
                "source_url": "https://www.healthline.com/health/natural-remedies-to-reduce-eczema-symptoms",
            },
            {
                "remedy_name": "Plain Petrolatum / Ceramide Emollient",
                "helps_with": "Locking moisture into a compromised skin barrier.",
                "general_usage": "Apply generously at least twice daily onto clean damp intact skin.",
                "evidence_level": "Strong Consensus Support (Dermatology Standard Care)",
                "irritation_allergy_risks": "Very low when fragrance-free and lanolin-free.",
                "who_should_avoid": "Avoid occluding actively oozing infected wounds without clinician direction.",
                "when_to_seek_medical_attention": "If flare signs persist or infection signs appear.",
                "is_appropriate": True,
                "source_name": "Medical News Today",
                "source_url": "https://www.medicalnewstoday.com/articles/324228",
            },
        ],
    },
    {
        "slug": "psoriasis",
        "name": "Psoriasis",
        "aliases": ["Chronic plaque psoriasis", "Guttate Psoriasis", "Psoriasis Vulgaris"],
        "category": "Inflammatory Papulosquamous Disorders",
        "overview": "Chronic immune-mediated inflammatory disorder causing well-demarcated raised plaques covered with silvery-white scale on elbows, knees, scalp, or lower back.",
        "common_symptoms": [
            "Well-demarcated raised plaques with dry silvery-white scaling",
            "Itching, tightness, or painful skin fissures",
            "Possible nail pitting or finger/toe joint stiffness",
        ],
        "warning_signs": [
            "Joint pain/swelling (psoriatic arthritis screen)",
            "Rapid widespread redness or pus-filled bumps with fever",
        ],
        "when_to_consult": [
            "Any persistent plaques, scalp/nail/fold involvement, or joint symptoms",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/psoriasis",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Dermatologists manage psoriasis with medical topicals (vitamin D analogues, corticosteroids), narrowband UVB phototherapy, or systemic/biologic treatments.",
            ],
            "basic_skincare": [
                "Soften dry plaques with thick fragrance-free moisturizers after lukewarm baths.",
            ],
            "things_to_avoid": [
                "Picking or scraping scales off (can trigger new plaques — Koebner response).",
                "Sunburn or harsh DIY acid/tar mixtures.",
            ],
            "when_professional_needed": [
                "Moderate-to-severe plaques, painful cracks, or joint stiffness.",
            ],
            "urgent_warnings": [
                "Widespread fiery erythema covering most of the body or pustular flares with fever.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/psoriasis",
        },
        "remedies": [
            {
                "remedy_name": "Lukewarm Moisturizing Soak + Thick Emollient",
                "helps_with": "Softening adherent surface scale and reducing painful cracking.",
                "general_usage": "Soak briefly in lukewarm water (plain or colloidal oatmeal), pat dry softly, and apply petrolatum ointment.",
                "evidence_level": "Standard Supportive Care",
                "irritation_allergy_risks": "Hot water strips oils; discontinue if stinging occurs.",
                "who_should_avoid": "Anyone with fissured bleeding plaques showing signs of infection.",
                "when_to_seek_medical_attention": "For ongoing medical therapy or joint pain.",
                "is_appropriate": True,
                "source_name": "Medical News Today",
                "source_url": "https://www.medicalnewstoday.com/articles/314525",
            }
        ],
    },
    {
        "slug": "tinea-corporis",
        "name": "Tinea Corporis",
        "aliases": ["Tinea Cruris", "Tinea Faciei", "Ringworm", "FU-ringworm", "FU-athlete-foot", "Onychomycosis"],
        "category": "Superficial Fungal Infections",
        "overview": "Contagious superficial dermatophyte fungal infection typically forming outward-spreading ring-shaped scaly plaques with a raised active border.",
        "common_symptoms": [
            "Itchy circular or oval scaly patches with a raised leading border",
            "Central clearing as the ring expands outward",
        ],
        "warning_signs": [
            "Scalp hair loss/boggy swelling, pus, or rapid worsening after steroid creams",
        ],
        "when_to_consult": [
            "Fungal skin infections generally require confirmed OTC or prescription antifungal medication",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/tinea-corporis",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Standard treatment involves targeted topical antifungals (e.g., terbinafine, clotrimazole) or oral antifungals prescribed by a doctor for scalp/nail/extensive disease.",
            ],
            "basic_skincare": [
                "Keep skin folds clean and thoroughly dry after washing; wear loose cotton garments.",
            ],
            "things_to_avoid": [
                "Leftover steroid creams (mask inflammation and spread fungus — steroid-modified tinea).",
                "Raw garlic pastes, vinegar burns, or sharing towels/footwear.",
            ],
            "when_professional_needed": [
                "Scalp, nail, facial, or persistent spreading patches.",
            ],
            "urgent_warnings": [
                "Secondary bacterial pus, painful swollen scalp boggy nodules, or fever.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/tinea-corporis",
        },
        "remedies": [
            {
                "remedy_name": "Strict Dryness & Hygiene Support (Not a Cure Alone)",
                "helps_with": "Limiting fungal spread and calming surface moisture.",
                "general_usage": "Wash gently with mild soap and water, dry completely with a separate towel, and change damp clothes promptly while obtaining medical antifungal care.",
                "evidence_level": "Supportive Hygiene Only (Medical Antifungals Required)",
                "irritation_allergy_risks": "None when done gently.",
                "who_should_avoid": "Do not rely solely on home remedies; avoid irritating garlic/vinegar DIY mixes.",
                "when_to_seek_medical_attention": "Promptly for confirmed antifungal therapy or scalp/nail involvement.",
                "is_appropriate": True,
                "source_name": "Medical News Today",
                "source_url": "https://www.medicalnewstoday.com/articles/320911",
            }
        ],
    },
    {
        "slug": "vitiligo",
        "name": "Vitiligo",
        "aliases": ["Skin spots or pigmentation", "Post-Inflammatory hypopigmentation"],
        "category": "Pigmentary Disorders",
        "overview": "Autoimmune pigmentary disorder causing smooth, well-demarcated milky-white depigmented patches due to selective loss of melanocytes.",
        "common_symptoms": [
            "Flat chalk-white patches without surface scaling",
            "Often symmetric around hands, face, wrists, or joints",
        ],
        "warning_signs": [
            "Rapid spread or sunburn blistering on depigmented patches",
        ],
        "when_to_consult": [
            "Dermatologist diagnosis (Wood's lamp) and medical options such as targeted topicals or phototherapy",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/vitiligo",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Medical evaluation may include Wood's lamp testing, topical immunomodulators, or narrowband UVB phototherapy.",
            ],
            "basic_skincare": [
                "Protect depigmented patches daily with broad-spectrum SPF 30–50+ mineral sunscreen.",
            ],
            "things_to_avoid": [
                "Unproven herbal oils, psoralen plant juices in sunlight, or harsh bleaching chemicals.",
            ],
            "when_professional_needed": [
                "Expanding patches or differential diagnosis vs fungal tinea versicolor.",
            ],
            "urgent_warnings": [
                "Severe sunburn blistering on unprotected patches.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/vitiligo",
        },
        "remedies": [
            {
                "remedy_name": "No Proven Natural Repigmentation Cure — Daily UV Sun Protection Only",
                "helps_with": "Preventing painful sunburn on pigment-free skin.",
                "general_usage": "Apply broad-spectrum SPF 30+ sunscreen daily and wear protective clothing.",
                "evidence_level": "Photoprotection Consensus (No Proven Herbal Cure Exists)",
                "irritation_allergy_risks": "Minimal with zinc oxide/titanium dioxide mineral sunscreens.",
                "who_should_avoid": "Anyone attempting unproven DIY herbal light-sensitizing rubs.",
                "when_to_seek_medical_attention": "Consult a dermatologist for evidence-based repigmentation care.",
                "is_appropriate": False,
                "unavailable_reason": "There are no proven home remedies or natural cures that restore lost melanocytes in vitiligo. Home care is limited to UV sun protection alongside dermatology care.",
                "source_name": "Healthline",
                "source_url": "https://www.healthline.com/health/skin-disorders/vitiligo-pictures",
            }
        ],
    },
    {
        "slug": "melasma",
        "name": "Melasma",
        "aliases": ["Post-Inflammatory hyperpigmentation", "Hyperpigmentation disorder"],
        "category": "Pigmentary Disorders",
        "overview": "Acquired symmetric brown or grayish-brown facial hyperpigmentation commonly linked to sun exposure, heat, and hormonal factors.",
        "common_symptoms": [
            "Flat symmetric darker patches on cheeks, forehead, or upper lip",
        ],
        "warning_signs": [
            "Any isolated changing, asymmetric, raised, or bleeding pigmented spot",
        ],
        "when_to_consult": [
            "Stubborn pigmentation or any atypical dark spot requiring dermoscopy",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/melasma",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Dermatologists advise strict photoprotection and may prescribe targeted lightening topicals or clinical peels.",
            ],
            "basic_skincare": [
                "Daily tinted broad-spectrum SPF 50+ sunscreen (with iron oxides) and wide-brimmed hats.",
            ],
            "things_to_avoid": [
                "Lemon juice, vinegar peels, or unprescribed steroid-bleaching mixtures.",
            ],
            "when_professional_needed": [
                "Persistent patches or uncertainty distinguishing from suspicious pigmented lesions.",
            ],
            "urgent_warnings": [
                "Asymmetry, border irregularity, multi-colour change, or bleeding.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/melasma",
        },
        "remedies": [
            {
                "remedy_name": "Daily Tinted Mineral Photoprotection",
                "helps_with": "Preventing UV and visible-light darkening of existing patches.",
                "general_usage": "Apply generously every morning and reapply every 2 hours outdoors.",
                "evidence_level": "Strong Consensus Support (Preventive Care)",
                "irritation_allergy_risks": "Rare; select fragrance-free non-comedogenic mineral sunscreen.",
                "who_should_avoid": "Do not apply acidic DIY peels or citrus juice.",
                "when_to_seek_medical_attention": "If an isolated dark spot changes shape, border, or bleeds.",
                "is_appropriate": True,
                "source_name": "Healthline",
                "source_url": "https://www.healthline.com/health/melasma",
            }
        ],
    },
    {
        "slug": "melanoma",
        "name": "Melanoma",
        "aliases": ["mel", "Malignant Melanoma"],
        "category": "Skin Cancer & Suspicious Lesions",
        "overview": "Serious malignant cancer of melanocytes. Requires prompt in-person dermatoscopic examination and surgical biopsy — visual screening cannot rule in or rule out melanoma.",
        "common_symptoms": [
            "ABCDE features: Asymmetry, Border irregularity, Colour variation, Diameter > 6 mm, Evolving change",
            "Bleeding, itching, crusting, or new 'ugly duckling' dark spot",
        ],
        "warning_signs": [
            "Any changing mole or newly appearing uneven dark/multi-coloured spot",
        ],
        "when_to_consult": [
            "Promptly / urgently schedule a dermatologist skin exam and biopsy",
        ],
        "is_cancer_or_precancerous": True,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/melanoma",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Definitive management requires dermatologist biopsy, staging, and surgical excision under specialist oncology/dermatology care.",
            ],
            "basic_skincare": [
                "Protect surrounding skin from UV exposure and friction while awaiting prompt appointment.",
            ],
            "things_to_avoid": [
                "NEVER attempt home remedies, caustic salves, cutting, freezing, or delaying evaluation.",
            ],
            "when_professional_needed": [
                "Mandatory immediate specialist evaluation.",
            ],
            "urgent_warnings": [
                "Rapid enlargement, spontaneous bleeding, ulceration, or firm satellite nodules.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/abcdes-of-melanoma",
        },
        "remedies": [
            {
                "remedy_name": "Medical Evaluation Required — No Home Remedies",
                "helps_with": "Home remedies cannot treat skin cancer.",
                "general_usage": "Not applicable. Schedule an urgent in-person dermatologist examination.",
                "evidence_level": "Contraindicated",
                "irritation_allergy_risks": "DIY treatments delay life-saving diagnosis and cause tissue injury.",
                "who_should_avoid": "Everyone — never apply home remedies to suspicious lesions.",
                "when_to_seek_medical_attention": "Immediately.",
                "is_appropriate": False,
                "unavailable_reason": "This result may require professional medical evaluation. Home remedies cannot treat skin cancer or replace medical treatment. Please consult a qualified dermatologist.",
                "source_name": "Healthline",
                "source_url": "https://www.healthline.com/health/skin-cancer",
            }
        ],
    },
    {
        "slug": "basal-cell-carcinoma",
        "name": "Basal Cell Carcinoma",
        "aliases": ["bcc"],
        "category": "Skin Cancer & Suspicious Lesions",
        "overview": "Common locally invasive keratinocyte skin cancer arising on sun-exposed areas, often appearing as a pearly translucent bump or recurrent bleeding non-healing sore.",
        "common_symptoms": [
            "Pearly/pink nodule with tiny surface blood vessels",
            "Sore that bleeds, scabs, and fails to heal completely",
        ],
        "warning_signs": [
            "Persistent sore > 3–4 weeks or pearly rolled-edge lesion on face/neck/trunk",
        ],
        "when_to_consult": [
            "Prompt dermatologist evaluation and biopsy",
        ],
        "is_cancer_or_precancerous": True,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/basal-cell-carcinoma",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Confirmed Basal Cell Carcinoma is treated medically/surgically by dermatologists (e.g., excision or Mohs surgery).",
            ],
            "basic_skincare": [
                "Keep clean and gently protected until seen by a dermatologist.",
            ],
            "things_to_avoid": [
                "NEVER apply home salves, acids, or herbal pastes.",
            ],
            "when_professional_needed": [
                "Mandatory dermatologist confirmation and biopsy.",
            ],
            "urgent_warnings": [
                "Recurrent spontaneous bleeding or enlarging pearly ulcer.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/basal-cell-carcinoma",
        },
        "remedies": [
            {
                "remedy_name": "Medical Evaluation Required — No Home Remedies",
                "helps_with": "Home remedies cannot treat skin cancer.",
                "general_usage": "Not applicable.",
                "evidence_level": "Contraindicated",
                "irritation_allergy_risks": "Delay in treatment allows local tissue invasion.",
                "who_should_avoid": "Everyone.",
                "when_to_seek_medical_attention": "Promptly.",
                "is_appropriate": False,
                "unavailable_reason": "This result may require professional medical evaluation. Home remedies cannot treat skin cancer or replace medical treatment. Please consult a qualified dermatologist.",
                "source_name": "Healthline",
                "source_url": "https://www.healthline.com/health/skin-cancer",
            }
        ],
    },
    {
        "slug": "squamous-cell-carcinoma",
        "name": "Squamous Cell Carcinoma",
        "aliases": ["scc", "Cutaneous Squamous Cell Carcinoma"],
        "category": "Skin Cancer & Suspicious Lesions",
        "overview": "Malignant epidermal keratinocyte skin cancer often presenting as a firm, tender, crusted, scaly, or ulcerated nodule on sun-exposed skin.",
        "common_symptoms": [
            "Firm, tender scaly nodule or indurated ulcerating lesion",
        ],
        "warning_signs": [
            "Rapidly growing firm sore or crusted bleeding bump",
        ],
        "when_to_consult": [
            "Urgent dermatologist consultation and tissue biopsy",
        ],
        "is_cancer_or_precancerous": True,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/cutaneous-squamous-cell-carcinoma",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Requires surgical/oncologic dermatological removal and staging.",
            ],
            "basic_skincare": [
                "Keep covered cleanly if catching on clothes while awaiting urgent clinical visit.",
            ],
            "things_to_avoid": [
                "NEVER use home remedies or attempt home excision.",
            ],
            "when_professional_needed": [
                "Mandatory urgent dermatologist care.",
            ],
            "urgent_warnings": [
                "Fast growth, deep tenderness, bleeding, or swollen nearby lymph nodes.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/cutaneous-squamous-cell-carcinoma",
        },
        "remedies": [
            {
                "remedy_name": "Medical Evaluation Required — No Home Remedies",
                "helps_with": "Home remedies cannot treat skin cancer.",
                "general_usage": "Not applicable.",
                "evidence_level": "Contraindicated",
                "irritation_allergy_risks": "Delay increases risk of local invasion or spread.",
                "who_should_avoid": "Everyone.",
                "when_to_seek_medical_attention": "Promptly.",
                "is_appropriate": False,
                "unavailable_reason": "This result may require professional medical evaluation. Home remedies cannot treat skin cancer or replace medical treatment. Please consult a qualified dermatologist.",
                "source_name": "Healthline",
                "source_url": "https://www.healthline.com/health/skin-cancer",
            }
        ],
    },
    {
        "slug": "actinic-keratosis",
        "name": "Actinic Keratosis",
        "aliases": ["akiec", "Acitinic Keratosis", "Solar Keratosis"],
        "category": "Precancerous Skin Lesions",
        "overview": "Sun-induced precancerous rough, gritty, or scaly lesion on chronically sun-exposed skin carrying risk of progression to squamous cell carcinoma.",
        "common_symptoms": [
            "Sandpaper-like persistent rough spot on face, scalp, ears, or forearms",
        ],
        "warning_signs": [
            "Spot thickens, becomes tender/painful, or bleeds",
        ],
        "when_to_consult": [
            "Schedule dermatologist assessment for diagnosis and clinical lesion management",
        ],
        "is_cancer_or_precancerous": True,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/actinic-keratosis",
        "last_reviewed": "2026-12-01",
        "treatment": {
            "general_treatment_options": [
                "Dermatologists treat precancerous actinic keratoses clinically (e.g., cryotherapy or prescription field therapies).",
            ],
            "basic_skincare": [
                "Consistent daily broad-spectrum UV protection.",
            ],
            "things_to_avoid": [
                "DIY vinegar, acidic exfoliants, or unverified herbal pastes.",
            ],
            "when_professional_needed": [
                "All suspected precancerous sun spots require specialist skin checks.",
            ],
            "urgent_warnings": [
                "Induration, rapid elevation, bleeding, or soreness.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/actinic-keratosis",
        },
        "remedies": [
            {
                "remedy_name": "Medical Evaluation Required — No Home Remedies",
                "helps_with": "Precancerous lesions require clinical dermatology care.",
                "general_usage": "Not applicable.",
                "evidence_level": "Contraindicated",
                "irritation_allergy_risks": "DIY remedies do not treat precancerous dysplasia.",
                "who_should_avoid": "Everyone.",
                "when_to_seek_medical_attention": "Promptly.",
                "is_appropriate": False,
                "unavailable_reason": "This result may require professional medical evaluation. Home remedies cannot treat precancerous lesions or skin cancer or replace medical treatment. Please consult a qualified dermatologist.",
                "source_name": "DermNet NZ",
                "source_url": "https://dermnetnz.org/topics/actinic-keratosis",
            }
        ],
    },
    {
        "slug": "seborrheic-dermatitis",
        "name": "Seborrheic Dermatitis",
        "aliases": ["Seborrhoeic Dermatitis", "Dandruff", "Cradle Cap"],
        "category": "Inflammatory & Papulosquamous Disorders",
        "overview": "Common chronic inflammatory skin condition affecting oil-rich areas such as the scalp, eyebrows, sides of the nose, and chest, causing flaky scales and mild redness.",
        "common_symptoms": [
            "Flaky white or yellowish scales on the scalp, eyebrows, or nasolabial folds",
            "Mild redness and itching in oil-rich skin areas",
        ],
        "warning_signs": [
            "Widespread redness, oozing, yellow crusting, or signs of secondary infection",
        ],
        "when_to_consult": [
            "Persistent or widespread scaling, hair loss, or lack of improvement with gentle cleansing",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/seborrhoeic-dermatitis",
        "last_reviewed": "2026-12-14",
        "treatment": {
            "general_treatment_options": [
                "Clinicians may recommend medicated anti-dandruff shampoos (e.g., ketoconazole, selenium sulfide, or zinc pyrithione) or short-term topical anti-inflammatory creams.",
            ],
            "basic_skincare": [
                "Cleanse affected areas gently with a mild fragrance-free cleanser and lukewarm water.",
            ],
            "things_to_avoid": [
                "Harsh soaps, alcohol-based hair products, and picking or scratching adherent scales.",
            ],
            "when_professional_needed": [
                "Severe flaking, weeping, or symptoms that do not respond to routine gentle care.",
            ],
            "urgent_warnings": [
                "Spreading warmth, pus, or painful swelling suggesting secondary bacterial infection.",
            ],
            "source_name": "DermNet NZ",
            "source_url": "https://dermnetnz.org/topics/seborrhoeic-dermatitis",
        },
        "remedies": [
            {
                "remedy_name": "Gentle Cleansing & Conservative Scale Softening",
                "helps_with": "Loosening surface flakes and reducing mild surface irritation without treating the underlying condition.",
                "general_usage": "Wash gently with lukewarm water and a mild fragrance-free cleanser; a small amount of plain mineral oil or petrolatum may be used briefly to soften thick scalp scales before washing.",
                "evidence_level": "Standard Supportive Care (Dermatology Consensus)",
                "irritation_allergy_risks": "Minimal with fragrance-free products; discontinue if stinging or redness increases.",
                "who_should_avoid": "Anyone with broken, oozing, or infected skin.",
                "when_to_seek_medical_attention": "If widespread redness, oozing, yellow crusting, or persistent flares occur.",
                "is_appropriate": True,
                "source_name": "DermNet NZ",
                "source_url": "https://dermnetnz.org/topics/seborrhoeic-dermatitis",
            }
        ],
    },
    {
        "slug": "allergic-contact-dermatitis",
        "name": "Allergic Contact Dermatitis",
        "aliases": [
            "Allergic Contact Dermatitis + Contact Dermatitis + Textile Dermatitis",
            "Contact Dermatitis",
            "Textile Dermatitis",
        ],
        "category": "Inflammatory & Barrier Dermatoses",
        "overview": "Delayed allergic skin reaction triggered by direct contact with a specific allergen (such as nickel, fragrances, preservatives, or textile dyes).",
        "common_symptoms": [
            "Itchy, red, well-demarcated rash at the site of contact",
            "Dryness, scaling, or small blisters in acute flares",
        ],
        "warning_signs": [
            "Blistering, facial or eyelid swelling, or signs of secondary infection",
        ],
        "when_to_consult": [
            "Persistent or recurrent rashes requiring patch testing to identify the trigger",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "AAD",
        "source_url": "https://www.aad.org/public/diseases/eczema/types/contact-dermatitis",
        "last_reviewed": "2026-12-14",
        "treatment": {
            "general_treatment_options": [
                "Identifying and strictly avoiding the offending allergen is the primary management step; clinicians may prescribe topical corticosteroids for acute flares.",
            ],
            "basic_skincare": [
                "Wash exposed skin gently with lukewarm water and apply a bland, fragrance-free emollient.",
            ],
            "things_to_avoid": [
                "Fragranced lotions, essential oils, and continued contact with suspected triggers.",
            ],
            "when_professional_needed": [
                "Widespread rash, facial involvement, or unclear trigger requiring patch testing.",
            ],
            "urgent_warnings": [
                "Severe blistering, facial/eyelid swelling, or spreading warmth and pus.",
            ],
            "source_name": "AAD",
            "source_url": "https://www.aad.org/public/diseases/eczema/types/contact-dermatitis",
        },
        "remedies": [
            {
                "remedy_name": "Trigger Avoidance & Cool Damp Compresses",
                "helps_with": "Calming temporary itching and preventing ongoing allergen exposure.",
                "general_usage": "Identify and avoid the suspected trigger; apply cool, damp, clean cloths to intact itchy skin and moisturize with plain fragrance-free petrolatum.",
                "evidence_level": "Standard Supportive Care (AAD)",
                "irritation_allergy_risks": "Avoid fragranced products and essential oils, which can worsen contact allergy.",
                "who_should_avoid": "Do not apply occlusive ointments over actively weeping or infected blisters.",
                "when_to_seek_medical_attention": "If blistering, facial/eyelid swelling, or signs of infection develop.",
                "is_appropriate": True,
                "source_name": "AAD",
                "source_url": "https://www.aad.org/public/diseases/eczema/types/contact-dermatitis",
            }
        ],
    },
    {
        "slug": "xerosis",
        "name": "Xerosis",
        "aliases": ["Dry Skin", "Xerosis Cutis"],
        "category": "Inflammatory & Barrier Dermatoses",
        "overview": "Common skin barrier dryness characterized by rough, flaky, or tight-feeling skin, often worsened by cold weather, low humidity, or hot bathing.",
        "common_symptoms": [
            "Dry, rough, flaky, or mildly itchy skin",
            "Fine surface scaling on lower legs, arms, or hands",
        ],
        "warning_signs": [
            "Deep painful cracks, bleeding, or spreading redness",
        ],
        "when_to_consult": [
            "Persistent dryness that cracks, bleeds, or does not improve with regular moisturization",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "AAD",
        "source_url": "https://www.aad.org/public/everyday-care/skin-care-basics/dry/dermatologists-tips-relieve-dry-skin",
        "last_reviewed": "2026-12-14",
        "treatment": {
            "general_treatment_options": [
                "Consistent barrier hydration with bland, fragrance-free creams or ointments.",
            ],
            "basic_skincare": [
                "Use lukewarm water for brief showers and apply a thick fragrance-free moisturizer.",
            ],
            "things_to_avoid": [
                "Hot water, harsh deodorant soaps, and fragranced skin products.",
            ],
            "when_professional_needed": [
                "Skin that cracks, bleeds, or shows signs of eczema or infection.",
            ],
            "urgent_warnings": [
                "Spreading redness, warmth, or pus around cracked skin.",
            ],
            "source_name": "AAD",
            "source_url": "https://www.aad.org/public/everyday-care/skin-care-basics/dry/dermatologists-tips-relieve-dry-skin",
        },
        "remedies": [
            {
                "remedy_name": "Lukewarm Bathing & Fragrance-Free Moisturization",
                "helps_with": "Supporting the skin barrier and relieving mild surface dryness and flaking.",
                "general_usage": "Bathe briefly in lukewarm (not hot) water, pat dry gently, and apply a thick fragrance-free cream or petrolatum ointment.",
                "evidence_level": "Strong Clinical Support (AAD)",
                "irritation_allergy_risks": "Minimal with plain fragrance-free ointments or creams.",
                "who_should_avoid": "Avoid applying thick ointments over actively infected or oozing skin.",
                "when_to_seek_medical_attention": "If deep painful cracks, bleeding, or signs of infection appear.",
                "is_appropriate": True,
                "source_name": "AAD",
                "source_url": "https://www.aad.org/public/everyday-care/skin-care-basics/dry/dermatologists-tips-relieve-dry-skin",
            }
        ],
    },
    {
        "slug": "keratosis-pilaris",
        "name": "Keratosis Pilaris",
        "aliases": ["Chicken Skin"],
        "category": "Follicular & Keratinization Disorders",
        "overview": "Harmless, common follicular condition causing small, rough, dry bumps, typically on the upper arms, thighs, or cheeks.",
        "common_symptoms": [
            "Small, rough, painless bumps around hair follicles",
            "Mild surrounding dryness or redness",
        ],
        "warning_signs": [
            "Painful, pus-filled, or rapidly spreading inflamed bumps",
        ],
        "when_to_consult": [
            "If bumps become painful, infected, or cosmetically bothersome despite gentle care",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "NHS",
        "source_url": "https://www.nhs.uk/conditions/keratosis-pilaris/",
        "last_reviewed": "2026-12-14",
        "treatment": {
            "general_treatment_options": [
                "Gentle daily moisturizing; clinicians may suggest mild keratolytic lotions if needed.",
            ],
            "basic_skincare": [
                "Use lukewarm water, mild soap-free cleansers, and regular fragrance-free moisturizers.",
            ],
            "things_to_avoid": [
                "Abrasive scrubbing, harsh exfoliants, and picking or squeezing bumps.",
            ],
            "when_professional_needed": [
                "Persistent inflammation or uncertainty about the diagnosis.",
            ],
            "urgent_warnings": [
                "Painful swelling, warmth, or pus indicating secondary infection.",
            ],
            "source_name": "NHS",
            "source_url": "https://www.nhs.uk/conditions/keratosis-pilaris/",
        },
        "remedies": [
            {
                "remedy_name": "Gentle Cleansing & Bland Moisturizing",
                "helps_with": "Softening dry skin around hair follicles without curing the underlying tendency.",
                "general_usage": "Wash gently with lukewarm water and a mild cleanser, then apply a bland fragrance-free moisturizer regularly; avoid scrubbing or picking.",
                "evidence_level": "Standard Supportive Care (NHS)",
                "irritation_allergy_risks": "Minimal with fragrance-free moisturizers; abrasive scrubbing increases irritation.",
                "who_should_avoid": "Anyone with broken or infected skin in the area.",
                "when_to_seek_medical_attention": "If redness, pain, or pus-filled bumps develop.",
                "is_appropriate": True,
                "source_name": "NHS",
                "source_url": "https://www.nhs.uk/conditions/keratosis-pilaris/",
            }
        ],
    },
    {
        "slug": "urticaria",
        "name": "Urticaria",
        "aliases": ["Hives", "Acute Urticaria"],
        "category": "Inflammatory & Allergic Skin Conditions",
        "overview": "Raised, itchy welts (wheals) on the skin that often appear and fade within hours, commonly triggered by allergens, heat, stress, or infections.",
        "common_symptoms": [
            "Itchy, raised pink or red welts that blanch when pressed",
            "Individual welts that change shape or resolve within 24 hours",
        ],
        "warning_signs": [
            "Difficulty breathing, swelling of the lips, tongue, or throat, dizziness, or fainting (possible anaphylaxis — seek emergency care immediately)",
        ],
        "when_to_consult": [
            "Hives lasting longer than 6 weeks, or any hives accompanied by systemic symptoms",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "NHS",
        "source_url": "https://www.nhs.uk/conditions/hives/",
        "last_reviewed": "2026-12-14",
        "treatment": {
            "general_treatment_options": [
                "Avoiding known triggers and using clinician-recommended non-drowsy antihistamines for symptom relief.",
            ],
            "basic_skincare": [
                "Keep skin cool, wear loose cotton clothing, and avoid hot baths.",
            ],
            "things_to_avoid": [
                "Scratching, tight clothing, alcohol, and overheating.",
            ],
            "when_professional_needed": [
                "Recurrent or chronic hives lasting more than 6 weeks.",
            ],
            "urgent_warnings": [
                "Breathing difficulty, throat or tongue swelling, or dizziness requires immediate emergency medical care.",
            ],
            "source_name": "NHS",
            "source_url": "https://www.nhs.uk/conditions/hives/",
        },
        "remedies": [
            {
                "remedy_name": "Cool Compresses & Loose Cotton Clothing (Mild Uncomplicated Hives Only)",
                "helps_with": "Temporarily soothing mild itching and avoiding heat/friction triggers; does not treat severe allergic reactions.",
                "general_usage": "For mild, uncomplicated hives without systemic symptoms, apply a cool damp cloth and wear loose cotton clothing while avoiding known triggers.",
                "evidence_level": "Standard Supportive Care (NHS)",
                "irritation_allergy_risks": "Minimal; do not use ice directly on skin.",
                "who_should_avoid": "Anyone with breathing difficulty, lip/tongue/throat swelling, or dizziness must seek emergency care immediately rather than using home care.",
                "when_to_seek_medical_attention": "Seek emergency care immediately for breathing difficulty, throat/tongue swelling, or dizziness; consult a clinician if hives persist.",
                "is_appropriate": True,
                "source_name": "NHS",
                "source_url": "https://www.nhs.uk/conditions/hives/",
            }
        ],
    },
    {
        "slug": "insect-bite-reaction",
        "name": "Insect Bite Reaction",
        "aliases": ["Insect Bite", "Bug Bite", "Insect Sting"],
        "category": "Inflammatory & Environmental Skin Reactions",
        "overview": "Localized redness, mild swelling, and itching following an uncomplicated insect bite or sting.",
        "common_symptoms": [
            "Small, raised, itchy red bump at the bite site",
            "Mild localized swelling that improves over a few days",
        ],
        "warning_signs": [
            "Spreading redness, increasing pain, pus, fever, or severe allergic reaction (breathing difficulty, facial/throat swelling, dizziness)",
        ],
        "when_to_consult": [
            "If redness spreads, pain worsens, pus/fever develops, or any signs of severe allergic reaction appear",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "NHS",
        "source_url": "https://www.nhs.uk/conditions/insect-bites-and-stings/",
        "last_reviewed": "2026-12-14",
        "treatment": {
            "general_treatment_options": [
                "Uncomplicated bites are typically managed with cool compresses and clinician- or pharmacist-recommended antihistamines or mild topical creams.",
            ],
            "basic_skincare": [
                "Wash the area gently with soap and water and apply a cool damp cloth.",
            ],
            "things_to_avoid": [
                "Scratching (increases infection risk) and unverified home mixtures.",
            ],
            "when_professional_needed": [
                "Spreading redness, pus, fever, or persistent swelling.",
            ],
            "urgent_warnings": [
                "Difficulty breathing, swelling of the face/mouth/throat, or dizziness requires immediate emergency medical care.",
            ],
            "source_name": "NHS",
            "source_url": "https://www.nhs.uk/conditions/insect-bites-and-stings/",
        },
        "remedies": [
            {
                "remedy_name": "Gentle Cleansing & Cool Compress (Uncomplicated Bites Only)",
                "helps_with": "Temporarily easing mild localized itching and swelling.",
                "general_usage": "Wash the bite gently with soap and water and apply a cool, damp cloth or wrapped ice pack for short periods; avoid scratching.",
                "evidence_level": "Standard Supportive Care (NHS)",
                "irritation_allergy_risks": "Do not place ice directly on bare skin.",
                "who_should_avoid": "Anyone with spreading redness, pus, fever, or signs of severe allergic reaction must seek medical or emergency care immediately.",
                "when_to_seek_medical_attention": "If redness spreads, pain/pus/fever develops, or breathing difficulty or facial/throat swelling occurs.",
                "is_appropriate": True,
                "source_name": "NHS",
                "source_url": "https://www.nhs.uk/conditions/insect-bites-and-stings/",
            }
        ],
    },
    {
        "slug": "pityriasis-rosea",
        "name": "Pityriasis Rosea",
        "aliases": ["Pityriasis Rosea"],
        "category": "Inflammatory & Papulosquamous Disorders",
        "overview": "Common, self-limiting rash that often begins with a larger oval 'herald patch' followed by smaller scaly patches on the trunk; it typically resolves on its own over several weeks.",
        "common_symptoms": [
            "Oval scaly patches on the chest, back, or abdomen",
            "Mild to moderate itching",
        ],
        "warning_signs": [
            "Severe itching, rash lasting longer than 3 months, or involvement of palms/soles (requires medical evaluation to confirm diagnosis)",
        ],
        "when_to_consult": [
            "If the diagnosis is uncertain, symptoms are severe, or the rash persists or worsens",
        ],
        "is_cancer_or_precancerous": False,
        "source_name": "NHS",
        "source_url": "https://www.nhs.uk/conditions/pityriasis-rosea/",
        "last_reviewed": "2026-12-14",
        "treatment": {
            "general_treatment_options": [
                "Because pityriasis rosea commonly resolves on its own, care focuses on symptom relief with bland emollients or clinician-recommended anti-itch treatments.",
            ],
            "basic_skincare": [
                "Use lukewarm water, soap-free cleansers, and plain fragrance-free moisturizers.",
            ],
            "things_to_avoid": [
                "Hot baths, fragranced soaps, and scratching.",
            ],
            "when_professional_needed": [
                "Uncertain diagnosis, severe itching, or rash persisting beyond 3 months.",
            ],
            "urgent_warnings": [
                "High fever, blistering, or widespread painful rash.",
            ],
            "source_name": "NHS",
            "source_url": "https://www.nhs.uk/conditions/pityriasis-rosea/",
        },
        "remedies": [
            {
                "remedy_name": "Lukewarm Bathing & Fragrance-Free Emollient",
                "helps_with": "Soothing mild itching while the rash resolves on its own; supportive care does not cure the condition.",
                "general_usage": "Bathe in lukewarm water using a mild soap-free cleanser and apply a plain fragrance-free moisturizer regularly.",
                "evidence_level": "Standard Supportive Care (NHS)",
                "irritation_allergy_risks": "Minimal with fragrance-free emollients; hot water can worsen itching.",
                "who_should_avoid": "Anyone with broken, blistered, or infected skin.",
                "when_to_seek_medical_attention": "If diagnosis is uncertain, itching is severe, or the rash persists or worsens.",
                "is_appropriate": True,
                "source_name": "NHS",
                "source_url": "https://www.nhs.uk/conditions/pityriasis-rosea/",
            }
        ],
    },
]


def seed_medical_knowledge(db: Session) -> None:
    """Idempotently seed disease_information, treatment_information, and natural_remedies."""
    for item in CURATED_CONDITIONS:
        disease = db.query(DiseaseInformation).filter(DiseaseInformation.slug == item["slug"]).first()
        if not disease:
            disease = DiseaseInformation(
                slug=item["slug"],
                name=item["name"],
                aliases_json=json.dumps(item["aliases"]),
                category=item["category"],
                overview=item["overview"],
                common_symptoms_json=json.dumps(item["common_symptoms"]),
                warning_signs_json=json.dumps(item["warning_signs"]),
                when_to_consult_json=json.dumps(item["when_to_consult"]),
                is_cancer_or_precancerous=item["is_cancer_or_precancerous"],
                source_name=item["source_name"],
                source_url=item["source_url"],
                last_reviewed=item["last_reviewed"],
            )
            db.add(disease)
            db.flush()

            t = item["treatment"]
            treatment = TreatmentInformation(
                disease_id=disease.id,
                general_treatment_options_json=json.dumps(t["general_treatment_options"]),
                basic_skincare_json=json.dumps(t["basic_skincare"]),
                things_to_avoid_json=json.dumps(t["things_to_avoid"]),
                when_professional_needed_json=json.dumps(t["when_professional_needed"]),
                urgent_warnings_json=json.dumps(t["urgent_warnings"]),
                clinical_disclaimer=(
                    "Educational information only. Does not constitute a prescription, drug dosage, "
                    "or personalized medical treatment order. Consult a qualified clinician."
                ),
                source_name=t["source_name"],
                source_url=t["source_url"],
            )
            db.add(treatment)

            for r in item["remedies"]:
                remedy = NaturalRemedy(
                    disease_id=disease.id,
                    remedy_name=r["remedy_name"],
                    helps_with=r["helps_with"],
                    general_usage=r["general_usage"],
                    evidence_level=r["evidence_level"],
                    irritation_allergy_risks=r["irritation_allergy_risks"],
                    who_should_avoid=r["who_should_avoid"],
                    when_to_seek_medical_attention=r["when_to_seek_medical_attention"],
                    is_appropriate=r["is_appropriate"],
                    unavailable_reason=r.get("unavailable_reason"),
                    source_name=r["source_name"],
                    source_url=r["source_url"],
                )
                db.add(remedy)

    # Seed any additional conditions from skin_conditions_symptoms.json
    from pathlib import Path
    symptoms_json = Path(__file__).resolve().parent.parent / "data" / "skin_conditions_symptoms.json"
    if symptoms_json.is_file():
        try:
            entries = json.loads(symptoms_json.read_text(encoding="utf-8"))
            existing_slugs = {row[0] for row in db.query(DiseaseInformation.slug).all()}
            for entry in entries:
                slug = entry.get("condition_slug")
                if not slug or slug in existing_slugs:
                    continue
                existing_slugs.add(slug)
                name = entry.get("condition_name", slug)
                db.add(
                    DiseaseInformation(
                        slug=slug,
                        name=name,
                        aliases_json=json.dumps(entry.get("model_class_labels", [name])),
                        category="Dermatological Condition",
                        overview=f"Clinical reference entry for {name}.",
                        common_symptoms_json=json.dumps(entry.get("common_symptoms", [])),
                        warning_signs_json=json.dumps(entry.get("warning_signs", [])),
                        when_to_consult_json=json.dumps(["Consult a dermatologist if persistent, changing, or symptomatic."]),
                        is_cancer_or_precancerous=any(
                            k in name.lower() for k in ("melanoma", "carcinoma", "sarcoma", "cancer", "bowen", "paget", "keratosis")
                        ),
                        source_name=entry.get("source_name", "DermNet NZ"),
                        source_url=entry.get("source_url", "https://dermnetnz.org/topics"),
                        last_reviewed=entry.get("last_reviewed", "2026-12-18"),
                    )
                )
        except Exception:
            pass

    db.commit()
