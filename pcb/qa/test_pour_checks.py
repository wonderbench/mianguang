"""Negative and positive fixtures for the V0.4 ground plane interpreter."""
import unittest
from shapely.geometry import Point

import check_release as q
import gerber_checks as g


class PourTests(unittest.TestCase):
    points = [(0,0),(8,0),(8,8),(0,8),(0,2),(2,2),(2,4),(4,4),(4,2),(2,2),(0,2)]

    def test_one_void(self):
        p = g._linear_cutins(self.points)
        self.assertEqual(p.area,60)
        self.assertFalse(p.covers(Point(3,3)))
        self.assertTrue(p.covers(Point(1,2)))

    def test_bad_bridges_or_self_intersections(self):
        bad = [
            [(0,0),(4,4),(0,4),(4,0)],
            self.points[:-1],
            self.points[:6]+self.points[6:9][::-1]+self.points[9:],
            [(0,1) if p==(0,2) else p for p in self.points],
            self.points+self.points,
            [(10,4) if p==(4,4) else p for p in self.points],
        ]
        for points in bad:
            with self.subTest(points=points), self.assertRaises(g.Unsupported):
                g._linear_cutins(points)

    def test_angle_round_trip_and_real_changes(self):
        def fill(angle, x=2., width=0):
            return q.normalize_pour_paths(dict(pourFill=[
                dict(path=[[1,2,'ARC',angle,x,5]],strokeWidth=width)]))
        self.assertEqual(fill(90), fill(89.99999999999898))
        self.assertNotEqual(fill(90), fill(90.00001))
        self.assertNotEqual(fill(90), fill(90,x=2.00001))
        self.assertNotEqual(fill(90), fill(90,width=1e-12))
