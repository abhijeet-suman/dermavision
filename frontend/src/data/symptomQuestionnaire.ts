import {
  SymptomFollowUpGroup,
  SymptomQuestion,
} from '../types/dermavision';

export const BODY_PART_OPTIONS = [
  'Face / Cheeks / Forehead',
  'Scalp / Hairline',
  'Neck / Chest',
  'Upper / Lower Back',
  'Inner Elbows / Behind Knees (Flexural Creases)',
  'Forearms / Hands / Fingers',
  'Groin / Waist / Skin Folds',
  'Legs / Calves / Feet / Nails',
  'Sun-Exposed Ears / Nose / Arms',
  'Multiple Regions / Widespread',
  'Other',
];

export const DURATION_OPTIONS = [
  'Less than 3 days',
  '3 to 7 days',
  '1 to 4 weeks',
  '1 to 6 months',
  'More than 6 months / Chronic',
  'Not sure',
];

const YES_NO_OPTIONS = ['Yes', 'No', 'Not sure', 'Not applicable'];

// 12 General clinical screening questions (questions 1 & 2 are Body Part & Duration selectors; 3-12 below)
export const GENERAL_SYMPTOM_QUESTIONS: SymptomQuestion[] = [
  {
    id: 'itchy',
    question: 'Is the affected area itchy?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'itchy',
  },
  {
    id: 'pain',
    question: 'Is there any pain or tenderness?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'pain',
  },
  {
    id: 'redness',
    question: 'Is there redness, warmth, or swelling?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'redness',
  },
  {
    id: 'dry_scaly',
    question: 'Is the affected area dry, flaky, or scaly?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'dry_scaly',
  },
  {
    id: 'blisters',
    question: 'Are there any blisters or fluid-filled bumps?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'blisters',
  },
  {
    id: 'bleeding_discharge',
    question: 'Is there any bleeding, oozing, or pus discharge?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'bleeding_discharge',
    isRedFlagWhenYes: true,
  },
  {
    id: 'size_increase',
    question: 'Has the affected area increased in size or spread outward?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'size_increase',
    isRedFlagWhenYes: true,
  },
  {
    id: 'colour_change',
    question: 'Has its colour, borders, or overall appearance changed recently?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'colour_change',
    isRedFlagWhenYes: true,
  },
  {
    id: 'recurrent',
    question: 'Have you experienced this skin condition before (recurrent flare-ups)?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'recurrent',
  },
  {
    id: 'triggers',
    question:
      'Have you noticed triggers such as cosmetics, chemicals, sunlight, tight clothing, or new skincare products?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'general',
    clinicalFeatureTag: 'triggers',
  },
];

// Disease-specific conditional follow-up questions grounded in DermNet NZ features
export const CONDITIONAL_SYMPTOM_QUESTIONS: SymptomQuestion[] = [
  // Acne / Follicular follow-ups
  {
    id: 'acne_comedones',
    question: 'Do you see blackheads, whiteheads, or small pimples/pustules in oily areas?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'acne',
    clinicalFeatureTag: 'comedones',
    helpText: 'DermNet NZ characterizes acne by open/closed comedones and inflammatory papules/pustules.',
  },
  {
    id: 'acne_deep_nodules',
    question: 'Are there deep, firm, painful lumps under the skin or acne scars?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'acne',
    clinicalFeatureTag: 'pain',
    isRedFlagWhenYes: true,
  },

  // Eczema / Psoriasis / Inflammatory barrier follow-ups
  {
    id: 'eczema_flexural',
    question: 'Are patches located in elbow creases, behind knees, wrists, or ankle folds (or thick plaques on elbows/knees)?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'eczema',
    clinicalFeatureTag: 'flexural',
    helpText: 'Flexural skin folds suggest dermatitis; silvery-scaly elbow/knee plaques can indicate psoriasis.',
  },
  {
    id: 'eczema_atopy_or_crust',
    question: 'Has scratching thickened the skin, or is there yellow crusting/oozing?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'eczema',
    clinicalFeatureTag: 'bleeding_discharge',
    isRedFlagWhenYes: true,
  },

  // Fungal / Tinea follow-ups
  {
    id: 'fungal_ring_border',
    question: 'Does the rash have a circular ring-like edge that is scalier on the border than in the middle?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'fungal',
    clinicalFeatureTag: 'fungal_ring',
    helpText: 'DermNet NZ notes tinea corporis typically spreads outward with a raised scaly leading edge.',
  },
  {
    id: 'fungal_steroid_spread',
    question: 'Did the rash spread further after applying an over-the-counter anti-itch or steroid cream?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'fungal',
    clinicalFeatureTag: 'size_increase',
    isRedFlagWhenYes: true,
  },

  // Pigmentary follow-ups
  {
    id: 'pigment_contrast',
    question: 'Are the patches flat, smooth, and noticeably lighter (chalk-white) or darker brown than surrounding skin?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'pigmentary',
    clinicalFeatureTag: 'pigment_patches',
  },
  {
    id: 'pigment_symmetry',
    question: 'Do the colour patches appear symmetrically on both sides of the face, hands, or body?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'pigmentary',
    clinicalFeatureTag: 'pigment_patches',
  },

  // Suspicious lesions / Skin Cancer ABCDE & BCC/SCC follow-ups
  {
    id: 'lesion_abcde',
    question: 'Does the spot have uneven/asymmetric borders or two or more colours (brown, black, red, white, or blue)?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'suspicious_lesion',
    clinicalFeatureTag: 'suspicious',
    isRedFlagWhenYes: true,
    helpText: 'DermNet NZ ABCDE melanoma features check Asymmetry, Border irregularity, Colour variation, Diameter, and Evolving change.',
  },
  {
    id: 'lesion_non_healing',
    question: 'Is it a pearly bump, rough sun-exposed spot, or persistent sore that crusts, bleeds easily, and fails to heal?',
    kind: 'choice',
    options: YES_NO_OPTIONS,
    category: 'conditional',
    followUpGroup: 'suspicious_lesion',
    clinicalFeatureTag: 'bleeding_discharge',
    isRedFlagWhenYes: true,
  },
];

export const FOLLOW_UP_GROUP_LABELS: Record<SymptomFollowUpGroup, string> = {
  acne: 'Blemish & Follicular Follow-up',
  eczema: 'Dryness, Scaling & Inflammatory Follow-up',
  fungal: 'Spreading Patch / Fungal Follow-up',
  pigmentary: 'Pigmentation Pattern Follow-up',
  suspicious_lesion: 'Lesion Change & ABCDE Safety Follow-up',
};

export function inferTriggeredFollowUpGroups(
  bodyPart: string,
  answers: Record<string, string>,
  manualGroups: SymptomFollowUpGroup[] = []
): SymptomFollowUpGroup[] {
  const groups = new Set<SymptomFollowUpGroup>(manualGroups);

  const isYes = (id: string) => answers[id] === 'Yes';

  if (
    bodyPart.includes('Face') ||
    bodyPart.includes('Neck / Chest') ||
    bodyPart.includes('Upper / Lower Back')
  ) {
    if (isYes('pain') || isYes('redness') || isYes('triggers')) {
      groups.add('acne');
    }
  }

  if (
    isYes('itchy') ||
    isYes('dry_scaly') ||
    isYes('recurrent') ||
    bodyPart.includes('Flexural')
  ) {
    groups.add('eczema');
  }

  if (
    (isYes('itchy') && (isYes('dry_scaly') || isYes('size_increase'))) ||
    bodyPart.includes('Groin') ||
    bodyPart.includes('Feet')
  ) {
    groups.add('fungal');
  }

  if (isYes('colour_change') && !isYes('bleeding_discharge')) {
    groups.add('pigmentary');
  }

  if (
    isYes('size_increase') ||
    isYes('colour_change') ||
    isYes('bleeding_discharge') ||
    bodyPart.includes('Sun-Exposed')
  ) {
    groups.add('suspicious_lesion');
  }

  return Array.from(groups);
}


