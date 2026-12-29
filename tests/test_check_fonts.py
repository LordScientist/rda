"""check_fonts.py must not call a real font missing, or a missing one real.
Run from the repo root with: python3 -m unittest discover tests"""
import contextlib
import gzip
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts"))
import check_fonts  # noqa: E402

GOOGLE = {"Fraunces": "100 300 400 700 900 400i 700i", "Sunflower": "300 500 700", "JetBrains Mono": "400 400i 800",
          "DM Sans": "400 700", "Molle": "400i"}
FACE = "@font-face { font-family: '%s'; font-style: %s; font-weight: %s; src: url(x.woff2) }"


def service(google_list=200, google_css=200, fontshare=200):
    """A stand-in for both font services. A status other than 200 makes that part fail."""
    asked = []

    def fetch(url):
        asked.append(url)
        u = urllib.parse.urlparse(url)
        q = urllib.parse.parse_qs(u.query)
        if "metadata" in u.path:
            body = {"familyMetadataList": [{"family": f, "fonts": {k: {} for k in v.split()}} for f, v in GOOGLE.items()]}
            return google_list, ")]}'\n" + json.dumps(body) if google_list == 200 else ""
        if "googleapis" in u.netloc:
            if google_css != 200:
                return google_css, ""
            family, _, axes = q["family"][0].partition(":")
            styles = GOOGLE.get(family, "").split()
            want = "400" if not axes else "400i" if axes == "ital@1" else axes.replace("wght@", "")
            return (200, FACE % (family, "normal", want)) if want in styles else (400, "")
        if fontshare != 200:
            return fontshare, ""
        slug = q["f[]"][0].split("@")[0]
        return 200, FACE % ("Satoshi", "normal", "300 900") + FACE % ("Satoshi", "italic", "300 900") if slug == "satoshi" else ""

    return mock.patch.object(check_fonts, "fetch", fetch), asked


def run(*names, **status):
    patch, asked = service(**status)
    out = io.StringIO()
    with patch, contextlib.redirect_stdout(out):
        code = check_fonts.main(["--json", *names])
    return code, json.loads(out.getvalue()), asked


class Fonts(unittest.TestCase):
    def setUp(self):
        """Work in an empty folder: a .rda folder left in this one would answer from its cache."""
        here, tmp = os.getcwd(), tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, here)
        os.chdir(tmp.name)

    def test_exact_name_weights_and_italic(self):
        code, [f], _ = run("Fraunces")
        self.assertEqual((code, f["source"], f["weights"], f["italic"]), (0, "Google Fonts", [100, 300, 400, 700, 900], True))

    def test_a_family_without_a_regular_weight_is_found(self):
        code, [f], _ = run("Sunflower")
        self.assertEqual((code, f["found"], f["weights"]), (0, True, [300, 500, 700]))
        self.assertIn("wght@", f["css"], "asking for the family alone would mean weight 400, which it lacks")

    def test_capitals_dont_matter(self):
        for typed, exact in (("jetbrains mono", "JetBrains Mono"), ("dm sans", "DM Sans"), ("  FRAUNCES ", "Fraunces")):
            _, [f], _ = run(typed)
            self.assertEqual(f.get("exact_name"), exact)

    def test_stylesheet_asks_only_for_styles_that_exist(self):
        _, fonts, _ = run("Fraunces", "Sunflower", "Molle")
        self.assertIn("0,900;1,400", fonts[0]["css_all"])
        self.assertIn("ital,wght@0,300;0,500;0,700&", fonts[1]["css_all"])
        self.assertIn("ital,wght@1,400&", fonts[2]["css_all"])

    def test_fontshare_is_checked_when_google_lacks_the_font(self):
        code, [f], _ = run("Satoshi")
        self.assertEqual((code, f["source"], f["italic"]), (0, "Fontshare", True))
        self.assertIn("satoshi@300,301,400,401", f["css_all"])

    def test_an_invented_font_is_missing_and_near_names_are_offered(self):
        code, [f], _ = run("Sunflowers")
        self.assertEqual((code, f["found"]), (1, False))
        self.assertIn("Sunflower", f["close"])
        self.assertEqual(run("Zzyzx Grotesk")[1][0]["close"], [])

    def test_a_service_that_fails_means_unknown_never_missing(self):
        for broken in ({"google_list": 500, "google_css": 0}, {"fontshare": 0}, {"fontshare": 503}):
            code, [f], _ = run("Nosuchfont", **broken)
            self.assertEqual((code, f["found"]), (3, None), broken)

    def test_without_googles_list_each_font_is_asked_for(self):
        _, fonts, _ = run("dm sans", "Sunflower", google_list=404)
        self.assertEqual([(f["exact_name"], f["weights"]) for f in fonts], [("DM Sans", [400, 700]), ("Sunflower", [300, 500, 700])])

    def test_the_list_is_fetched_once_for_many_fonts(self):
        _, _, asked = run("Fraunces", "DM Sans", "Sunflower")
        self.assertEqual(sum("metadata" in u for u in asked), 1)
        self.assertEqual(sum("css2" in u for u in asked), 0)

    def test_a_project_keeps_the_list_for_a_week(self):
        with tempfile.TemporaryDirectory() as d, contextlib.chdir(d):
            run("Fraunces")
            self.assertEqual(os.listdir(d), [], "nothing is written outside a project that uses RDA")
            os.mkdir(".rda")
            self.assertTrue(any("metadata" in u for u in run("Fraunces")[2]))
            code, [f], asked = run("jetbrains mono")
            self.assertEqual((code, f["exact_name"], asked), (0, "JetBrains Mono", []))
            kept = os.path.join(".rda", "fonts", "google-families.json")
            os.utime(kept, (0, 0))
            self.assertTrue(any("metadata" in u for u in run("Fraunces")[2]), "an old copy is fetched again")
            with open(kept, "w") as f:
                f.write("{broken")
            self.assertEqual(run("Fraunces")[0], 0)

    def test_answers_are_asked_for_compressed(self):
        class Answer(io.BytesIO):
            status, headers = 200, {"Content-Encoding": "gzip"}
        with mock.patch("urllib.request.urlopen", return_value=Answer(gzip.compress(b"hello"))) as opened:
            self.assertEqual(check_fonts.fetch("https://x.example"), (200, "hello"))
            self.assertEqual(opened.call_args[0][0].get_header("Accept-encoding"), "gzip")

    def test_an_italic_only_family_says_so(self):
        out = io.StringIO()
        with service()[0], contextlib.redirect_stdout(out):
            check_fonts.main(["Molle"])
        self.assertIn("italic only", out.getvalue())

    def test_weights_from_a_variable_font(self):
        self.assertEqual(check_fonts.parse_faces(FACE % ("A", "normal", "300 700")), ([300, 400, 500, 600, 700], False))


if __name__ == "__main__":
    unittest.main()
