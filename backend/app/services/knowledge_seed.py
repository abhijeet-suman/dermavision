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

    db.commit()
