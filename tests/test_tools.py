import unittest
import tempfile
import subprocess
import sys
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT/"fl-studio-remake"/"scripts"
sys.path.insert(0,str(S))
from common import mido, notes
from audit import compare, read
from guitar import compile_tab
from scipy.io.wavfile import read as wavread
import numpy as np


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        cls.run_tool(ROOT/"tests"/"fixture.py",cls.d)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def run_tool(cls, tool, *args, fail=False):
        p = subprocess.run([sys.executable,str(S/tool),*map(str,args)],cwd=cls.d,capture_output=True)
        if bool(p.returncode)!=fail:
            raise AssertionError(p.stderr)
        return p.stdout

    def test_line(self):
        self.run_tool("transcribe.py","line.wav","out","--solo")
        d = json.loads((self.d/"out/analysis.json").read_text())
        self.assertLess(abs(d["bpm"]-120),1)
        self.assertEqual([r[2] for r in d["notes"]],[60,64,67,72,71,67,64,62]*2)
        self.assertLess(max(abs(r[0]-i*.5) for i,r in enumerate(d["notes"])),.035)
        self.run_tool("fingering.py","out/notes.mid","finger")
        self.assertEqual(compare(read(self.d/"out/notes.mid"),read(self.d/"finger/strings.mid")),{"matched":16})

    def test_poly(self):
        self.run_tool("transcribe.py","triads.wav","poly","--bpm",120,"--threshold",.55)
        d = json.loads((self.d/"poly/analysis.json").read_text())
        self.assertEqual([r[1] for r in d["chords"]],["C","Am","F","G"])
        self.assertEqual(len(d["notes"]),12)

    def test_tab(self):
        self.run_tool("guitar.py",ROOT/"examples/shore.json","tab")
        mid = self.d/"tab/guitar.mid"
        self.assertEqual(mid.read_bytes(),(ROOT/"examples/shore.mid").read_bytes())
        rows,_ = notes(mid)
        self.assertEqual(len(rows),39)
        self.assertEqual([r[5] for r in rows[:5]],[1,2,3,4,5])
        self.assertEqual([r[5] for r in rows[5:8]],[5,4,3])
        wheels = [[m.pitch for m in t if m.type=="pitchwheel"] for t in mido.MidiFile(mid).tracks]
        self.assertEqual(sum(bool(w) for w in wheels),2)
        self.assertTrue(all(w[-1]==0 and max(w)==4096 for w in wheels if w))
        self.run_tool("guitar.py",ROOT/"examples/shore.json","tab",fail=True)

    def test_bend(self):
        import csv
        self.run_tool("preview.py",ROOT/"examples/shore.mid","lead.wav")
        self.run_tool("contour.py","lead.wav","curve.csv","--start",3.34,"--seconds",.64,"--target",71)
        with (self.d/"curve.csv").open() as f:
            curve = list(csv.DictReader(f))
        self.assertAlmostEqual(float(curve[0]["midi"]),69,delta=.08)
        self.assertAlmostEqual(float(curve[-1]["midi"]),71,delta=.08)

    def test_groove(self):
        for style in ("city","rock","club"):
            self.run_tool("groove.py",style+".mid","--style",style)
            rows,_ = notes(self.d/(style+".mid"))
            kick = [t for t,d,n,v,tr,ch in rows if ch==9 and n==36]
            bass = [t for t,d,n,v,tr,ch in rows if ch==6]
            self.assertTrue(set(kick)<=set(bass))
            self.assertEqual(len(kick),12 if style=="city" else 16)

    def test_collision(self):
        e = dict(beat=0,dur=1,string=1,fret=1)
        with self.assertRaises(ValueError):
            compile_tab(dict(bpm=120,events=[e,e]))

    def test_edit(self):
        src = ROOT/"examples/shore.mid"
        (self.d/"fix.json").write_text('[{"at":[2,0,1,48],"shift":64}]')
        self.run_tool("edit.py",src,"fix.json","edited.mid")
        report = compare(read(src),read(self.d/"edited.mid"))
        self.assertEqual(report["matched"],39)
        self.assertAlmostEqual(report["late"][0][2],74.07,places=1)

    def test_audio(self):
        self.run_tool("preview.py",ROOT/"examples/shore.mid","dry.wav")
        self.run_tool("amp.py","dry.wav","wet.wav")
        self.run_tool("compare.py","dry.wav","wet.wav","ab.wav","--seconds",2)
        sr,y = wavread(self.d/"ab.wav")
        self.assertLess(abs(len(y)/sr-5.833),.08)
        self.assertTrue(np.any(y))
        self.assertFalse(np.any(y[int(sr*2.75):int(sr*3)]))
        self.run_tool("compare.py","dry.wav","wet.wav","ab.wav",fail=True)

    @unittest.skipUnless(os.getenv("FL_BASIC"),"local FL20 Basic template not supplied")
    def test_fl(self):
        self.run_tool("fl20.py",os.environ["FL_BASIC"],ROOT/"examples/shore.mid","song.flp","root.wav")
        from fl20 import read as fl_read
        _,rows = fl_read(self.d/"song.flp")
        self.assertEqual(sum(len(d)//24 for k,d in rows if k==224),39)
        self.assertEqual(len(dict(rows)[233]),6*32)


if __name__=="__main__":
    unittest.main(verbosity=2)
