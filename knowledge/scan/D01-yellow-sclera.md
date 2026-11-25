---
id: D01
title: "Yellow white of the eye (gele oogwit, geelzucht)"
section: scan
type: scan-sign
status: unverified
professional_review: pending
sources:
  HAR: 'Harrison''s Manual of Medicine, jaundice chapter, as cited in Siris research batch 2.'
  MSD: 'MSD Manual Professional, Jaundice, as cited in Siris research batch 2.'
  JPM: 'Smartphone jaundice app, J Pers Med 2021;11:928 (PMC8466674), CC BY.'
  BIL: 'Mariakakis et al., BiliScreen, IMWUT 2017.'
  OUT: 'Outlaw et al., PLoS One 2020;15:e0216970 (PMC7051077), CC BY.'
  NG12: 'NICE NG12 Suspected cancer: recognition and referral (2015), as summarised by GPnotebook. Secondary source; read NICE text before launch.'
---

# D01. Yellow white of the eye (gele oogwit, geelzucht)
- **Looks like:** the white of the eye turns yellow. The colour sits mainly in the thin clear layer over the sclera. [V: OUT]
- **When it becomes visible:** from about 3 mg/dL (51 µmol/L) bilirubin [V: HAR]; from about 2 to 2.5 mg/dL in natural light [V: MSD]. Fluorescent light makes it harder to see. [V: HAR]
- **Look-alikes:** yellow room lighting or the phone's automatic colour correction; a pinguecula (a local yellow patch, not the whole white); yellow skin from carrots with a white sclera. [T]
- **Phone evidence:**
  - 80% sensitivity and 92.6% specificity at 1.5 mg/dL in a hospital group, with white paper as colour reference. [V: JPM]
  - 89.7% sensitivity and 96.8% specificity in 70 people, using a 3D-printed light box. [V: BIL]
  - Flash and no-flash pair from the phone screen, no colour card: r = 0.75 against blood bilirubin in 37 newborns. [V: OUT]
- **What Siris reports:** one of three levels only: "no yellow seen", "possibly yellow, retake in daylight", "clearly yellow". Never a bilirubin number. [project design rule]
- **Urgency:** clearly yellow and new: see a doctor within a few days. In adults aged 40 and over, UK guidance asks the GP to refer jaundice on a suspected-cancer pathway within 2 weeks, so the GP visit should not wait. [V: NG12, secondary]
- **Same day:** if the person feels unwell, is confused, has a fever or has belly pain. [T, verify]
- **Without a colour reference:** Siris reports at most "possibly yellow" and asks for a retake holding white paper, because warm room light alone can make a white eye read as yellow. [project design rule, shown in tests/test_scan.py]
- **Never:** say what is causing it.
