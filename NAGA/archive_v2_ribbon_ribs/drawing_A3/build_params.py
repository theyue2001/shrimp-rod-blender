# -*- coding: utf-8 -*-
"""Parameter overrides for the revised v2 handle (shared by build_handle143.py and extract_views.py).

User decision 2026-12-19 (marked by hand on the first v2 sheet, plus a photo of a handle with "40MM" / "6MM"):
    front section (front end of the handle to the scale frame)   26.1 -> 40       "4 cm"
    frontmost cylinder (ferrule)                                 dia 9.4 -> 6
    scale frame length                                           90 (unchanged)   "9 cm"
    scale frame diameter                                         middle 18 -> 19, both ends 17 -> 16

Chosen here, NOT specified by the user:
    the 40 mm = ferrule 20.8 + cone 12.1 + black band 2.6 + gold band 4.5.  Both bands keep their width;
        ferrule and cone grow in their old 12 : 7 ratio (12 + 7 = 19 -> 20.8 + 12.1 = 32.9).
    the bores shrink by 1 mm like the frame end: seat 14 -> 13 (it follows from the 1.5 mm wall), bore under the
        lattice 13.6 -> 12.6.  With 13.6 the bevelled rib sides would cut 0.2 mm below the bore at the frame ends.
    cap button 10.4 -> 10.0: the generator limits it to the flat of the smaller cap anyway.
    blank butt 7.8 -> 5.0, so the blank still fits into the dia 6 ferrule (the blank is not on the sheet).

These follow from the generator rules: gold bands / cone foot / cap dia 17.4 -> 16.4 (0.2 mm proud of the frame
end radius), barrel arc R2025 -> R676, scale tip radius 4.59 -> 5.08, handle length 129.55 -> 143.45.
"""
HANDLE_PARAMS = {
    "FERRULE_LENGTH": 20.8,
    "CONE_LENGTH": 12.1,
    "FERRULE_DIAMETER": 6.0,
    "OUTER_DIAMETER": 19.0,
    "BARREL_END_DIAMETER": 16.0,
    "LATTICE_BORE_DIAMETER": 12.6,
    "CAP_BUTTON_DIAMETER": 10.0,
    "BLANK_BUTT_DIAMETER": 5.0,
}
