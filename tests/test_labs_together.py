"""Ensure the shipped terminal can run both complete examples in one session."""
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from rockyscience import terminal
from rockyscience.labs import LabSession

def walkthrough():
    magnet=LabSession("magnet").guide()
    assert magnet[-1].startswith("check ")
    return magnet+["submit "+magnet[-1][6:],"receipt","replay",
        "lab diffraction",'probe {"op":"preview","exposures":[]}']+LabSession("diffraction").guide()[1:]+["quit"]

class WalkthroughTest(unittest.TestCase):
    def test_two_labs_claim_and_replay(self):
        inp=StringIO("\n".join(walkthrough())+"\n")
        out=StringIO()
        with patch("sys.stdin",inp), redirect_stdout(out):
            code=terminal.run(SimpleNamespace(tasks=str(terminal.DEFAULT_TASKS)))
        text=out.getvalue()
        self.assertEqual(code,0)
        self.assertEqual(text.count("Public lab claim verified and closed"),2)
        self.assertEqual(text.count('"claim_rechecked":true'),2)
        self.assertIn("941192",text)
        self.assertIn("67945521",text)

if __name__=="__main__":unittest.main()
