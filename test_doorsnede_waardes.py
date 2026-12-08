import unittest

import doorsnede_waardes as dw
import geometrie as g


class DoorsnedeWaardesTests(unittest.TestCase):
    def test_c24_rectangle_matches_analytic_section_properties(self):
        result = dw.bouw_doorsnede([
            {"materiaal": "C24", "type": "Hout_C24", "b": 150, "h": 300},
        ])
        eig = result["eig"]
        self.assertAlmostEqual(eig["A"], 45000)
        self.assertAlmostEqual(eig["Iy"], 337500000)
        self.assertAlmostEqual(eig["Iz"], 84375000)
        self.assertAlmostEqual(eig["massa"], 18.9)

    def test_mirrored_angles_can_be_composed_without_double_counting(self):
        result = dw.bouw_doorsnede([
            {"materiaal": "S235", "type": "Eigen_L", "h": 100, "b": 100, "t": 10,
             "orientatie": "Spiegel horizontaal"},
            {"materiaal": "S235", "type": "Eigen_L", "h": 100, "b": 100, "t": 10,
             "orientatie": "Basis", "plaatsing": "Rechts tegen", "ref": "1"},
        ])
        self.assertAlmostEqual(result["eig"]["A"], 3800)
        self.assertAlmostEqual(result["eig"]["yc"], 100)
        self.assertAlmostEqual(result["eig"]["h"], 100)

    def test_t_section_uses_flange_and_web_dimensions(self):
        result = dw.bouw_doorsnede([
            {"materiaal": "S235", "type": "Eigen_T", "h": 200, "b": 150,
             "t": 10, "tw": 8},
        ])
        self.assertAlmostEqual(result["eig"]["A"], 3020)

    def test_overlapping_parts_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "overlappen"):
            dw.bouw_doorsnede([
                {"materiaal": "S235", "type": "Plaat", "b": 100, "t": 10},
                {"materiaal": "S235", "type": "Plaat", "b": 100, "t": 10,
                 "plaatsing": "Handmatig", "dy": 0, "dz": 0},
            ])

    def test_narrow_diagonal_overlap_is_detected(self):
        lengte = (1000 ** 2 + 1370 ** 2) ** 0.5
        normaal = (-1370 / lengte * 0.02, 1000 / lengte * 0.02)
        p0, p1 = (-100, 100), (900, 1470)
        dunne_balk = [
            p0, p1, (p1[0] + normaal[0], p1[1] + normaal[1]),
            (p0[0] + normaal[0], p0[1] + normaal[1]),
        ]
        vierkant = [(1, g.rechthoek(1000, 1000, 500, 500))]
        self.assertTrue(dw._overlap(vierkant, [(1, dunne_balk)]))

    def test_invalid_angle_thickness_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "kleiner"):
            dw.bouw_doorsnede([
                {"materiaal": "S235", "type": "Eigen_L", "h": 10, "b": 20, "t": 10},
            ])


if __name__ == "__main__":
    unittest.main()
