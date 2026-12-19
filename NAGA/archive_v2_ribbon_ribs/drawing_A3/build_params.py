# -*- coding: utf-8 -*-
"""Parameter overrides for the revised v2 handle (shared by build_custom.py and extract_views.py).

All decisions are from 2026-12-19 and were given as hand marks on the sheet or on photos.

Specified by the user:
    cone (the piece between the thin front cylinder and the black band)   length 7 -> 40
        Third mark-up: the piece was circled on the sheet with "you wrote 12.1 mm here, I want this piece 40 mm".
        The first mark-up ("4 cm" over the front of the handle, a photo with "40MM") had been read as the whole
        front section = 40, which gave the 12.1; that reading was wrong.
    frontmost cylinder (ferrule)                                          dia 9.4 -> 6
    scale frame length                                                    90 (unchanged)   "9 cm"
    scale frame diameter                                                  middle 18 -> 19, both ends 17 -> 16
    inner tube (dia 4) runs on through cone and ferrule to the front end of the handle
        Second mark-up: red lines on section B-B, "the middle one must reach the front".  TUBE_THROUGH_FRONT below;
        the generator has no parameter for it, build_custom.py rebuilds the two meshes.

Chosen here, NOT specified by the user:
    ferrule length 12 -> 20.8.  It is left over from the first reading (front section 40 split 12 : 7).  The user saw
        20.8 on the sheet and changed only the cone, so it stays until they say otherwise.
    black band 2.6 and front gold band 4.5 keep their width; the 40 mm is the cone alone, without the black band.
    the bores shrink by 1 mm like the frame end: seat 14 -> 13 (it follows from the 1.5 mm wall), bore under the
        lattice 13.6 -> 12.6.  With 13.6 the bevelled rib sides would cut 0.2 mm below the bore at the frame ends.
    cap button 10.4 -> 10.0: the generator limits it to the flat of the smaller cap anyway.
    blank butt 7.8 -> 5.0, so the blank still fits into the dia 6 ferrule (the blank is not on the sheet).
    the tube ends flush with the front face (u = 0); ferrule + cone get a dia 4 through bore (ferrule wall 1 mm).

These follow from the generator rules: gold bands / cone foot / cap dia 17.4 -> 16.4 (0.2 mm proud of the frame
end radius), barrel arc R2025 -> R676, scale tip radius 4.59 -> 5.08, front section 26.1 -> 67.9,
handle length 129.55 -> 171.35.
"""
HANDLE_PARAMS = {
    "FERRULE_LENGTH": 20.8,
    "CONE_LENGTH": 40.0,
    "FERRULE_DIAMETER": 6.0,
    "OUTER_DIAMETER": 19.0,
    "BARREL_END_DIAMETER": 16.0,
    "LATTICE_BORE_DIAMETER": 12.6,
    "CAP_BUTTON_DIAMETER": 10.0,
    "BLANK_BUTT_DIAMETER": 5.0,
}

TUBE_THROUGH_FRONT = True
