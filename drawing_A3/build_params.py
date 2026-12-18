# -*- coding: utf-8 -*-
"""Parameter overrides for the 123 mm handle (shared by build_handle123.py and extract_views.py).

User decision 2026-12-07: handle = cone + decorative tube + rear end = 123 mm (thin rod in front excluded).
OD 18 / wall 1.5 / tube 90 / floral region 76 unchanged; cone and rear lengths x 33/73.8 (= 0.447):
    cone 58 -> 25.9, rear shoulder 8.6 -> 3.9, knurled ring 2.9 -> 1.3, end cap 4.3 -> 1.9
    25.9 + 90 + 3.9 + 1.3 + 1.9 = 123.0
"""
HANDLE_PARAMS = {
    "HANDLE_TAPER_LENGTH": 25.9,
    "REAR_SHOULDER_LENGTH": 3.9,
    "REAR_RING_WIDTH": 1.3,
    "END_CAP_LENGTH": 1.9,
}
